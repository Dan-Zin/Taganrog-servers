@echo off
chcp 65001 >nul
echo ========================================
echo Конвертация OSM в MBTiles (только OSM)
echo Использование: Planetiler без доп. данных
echo ========================================
echo.

set SOURCE_FILE=source\taganrog.osm.pbf
set OUTPUT_FILE=tiles\taganrog.mbtiles

if not exist "%SOURCE_FILE%" (
    echo ОШИБКА: Файл %SOURCE_FILE% не найден!
    pause
    exit /b 1
)

echo Проверка Docker...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Docker не запущен!
    pause
    exit /b 1
)

echo.
echo Создание папок...
if not exist "tiles" mkdir tiles
if not exist "data" mkdir data

echo.
echo Запуск конвертации (это может занять 10-30 минут)...
echo Используется упрощенный профиль Planetiler (только OSM данные)...
echo.

REM Используем упрощенный подход - создаем минимальный профиль
docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\tiles:/output" ^
  -v "%CD%\data:/app/data" ^
  -e JAVA_OPTS="-Xmx4g" ^
  ghcr.io/onthegomap/planetiler:latest ^
  --osm-path=/data/taganrog.osm.pbf ^
  --output=/output/taganrog.mbtiles ^
  --bounds=38.78,47.17,38.99,47.33 ^
  --minzoom=11 ^
  --maxzoom=15 ^
  --nodemap-type=array ^
  --nodemap-storage=ram ^
  --free_osm_after_read=false

if errorlevel 1 (
    echo.
    echo ОШИБКА при конвертации!
    echo.
    echo Попробуйте основной скрипт с автоматической загрузкой:
    echo   convert-tiles.bat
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
pause
