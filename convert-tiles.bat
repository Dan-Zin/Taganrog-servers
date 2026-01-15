@echo off
chcp 65001 >nul
echo ========================================
echo Конвертация OSM в MBTiles
echo Использование: Planetiler (Docker)
echo ========================================
echo.

set SOURCE_FILE=source\taganrog.osm.pbf
set OUTPUT_FILE=tiles\taganrog.mbtiles

if not exist "%SOURCE_FILE%" (
    echo ОШИБКА: Файл %SOURCE_FILE% не найден!
    echo Поместите файл taganrog.osm.pbf в папку source\
    pause
    exit /b 1
)

echo Проверка наличия Docker...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Docker не установлен или не запущен!
    echo Установите Docker Desktop и запустите его
    pause
    exit /b 1
)

echo.
echo Создание папок...
if not exist "tiles" mkdir tiles
if not exist "data" mkdir data

echo.
echo Запуск конвертации (это может занять 15-45 минут)...
echo Используется Planetiler для создания тайлов...
echo Параметры: minzoom=11, maxzoom=15
echo.
echo ПРИМЕЧАНИЕ: При первом запуске будут скачаны дополнительные файлы
echo (lake_centerline, water_polygons, natural_earth) - это нормально
echo.

docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\tiles:/output" ^
  -v "%CD%\data:/app/data" ^
  -e JAVA_OPTS="-Xmx4g" ^
  ghcr.io/onthegomap/planetiler:latest ^
  --download ^
  --osm-path=/data/taganrog.osm.pbf ^
  --output=/output/taganrog.mbtiles ^
  --bounds=38.78,47.17,38.99,47.33 ^
  --minzoom=11 ^
  --maxzoom=15

if errorlevel 1 (
    echo.
    echo ОШИБКА при конвертации!
    echo.
    echo Возможные решения:
    echo   1. Проверьте подключение к интернету (нужно для загрузки доп. файлов)
    echo   2. Попробуйте упрощенный скрипт: convert-tiles-simple-osm.bat
    echo   3. Убедитесь, что Docker имеет достаточно памяти (минимум 4 ГБ)
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Конвертация завершена успешно!
echo ========================================
echo.
echo Файл создан: %OUTPUT_FILE%
echo.
echo Теперь можно запустить серверы:
echo   docker-compose up -d
echo.
pause
