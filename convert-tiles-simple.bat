@echo off
chcp 65001 >nul
echo ========================================
echo Конвертация OSM в MBTiles (Простой метод)
echo Использование: готового контейнера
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
echo Создание папки для тайлов...
if not exist "tiles" mkdir tiles

echo.
echo Запуск конвертации через Planetiler...
echo Это может занять 10-30 минут...
echo.

REM Используем готовый контейнер Planetiler
docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\tiles:/output" ^
  -e JAVA_OPTS="-Xmx4g" ^
  ghcr.io/onthegomap/planetiler:latest ^
  --osm-path=/data/taganrog.osm.pbf ^
  --output=/output/taganrog.mbtiles ^
  --bounds=38.78,47.17,38.99,47.33 ^
  --minzoom=11 ^
  --maxzoom=15

if errorlevel 1 (
    echo.
    echo ОШИБКА при конвертации!
    echo.
    echo Попробуйте альтернативный метод:
    echo   1. Установите Java 17+
    echo   2. Скачайте Planetiler: https://github.com/onthegomap/planetiler/releases
    echo   3. Запустите: java -Xmx4g -jar planetiler.jar --osm-path=source/taganrog.osm.pbf --output=tiles/taganrog.mbtiles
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
