@echo off
chcp 65001 >nul
echo ========================================
echo Конвертация OSM в MBTiles (Метод 2)
echo Использование: osmium + tippecanoe
echo ========================================
echo.

set SOURCE_FILE=source\taganrog.osm.pbf
set GEOJSON_FILE=source\taganrog.geojson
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
echo Шаг 1: Конвертация PBF в GeoJSON...
echo.

docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\source:/output" ^
  osmcode/osmium-tool ^
  export /data/taganrog.osm.pbf -o /output/taganrog.geojson --overwrite

if errorlevel 1 (
    echo ОШИБКА при конвертации в GeoJSON!
    pause
    exit /b 1
)

echo.
echo Шаг 2: Конвертация GeoJSON в MBTiles...
echo.

if not exist "tiles" mkdir tiles

docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\tiles:/output" ^
  -e TIPPECANOE_OPTIONS="-z19 -Z11 -r2.5" ^
  maptiler/tippecanoe ^
  tippecanoe -o /output/taganrog.mbtiles -z 19 -Z 11 /data/taganrog.geojson

if errorlevel 1 (
    echo ОШИБКА при конвертации в MBTiles!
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
