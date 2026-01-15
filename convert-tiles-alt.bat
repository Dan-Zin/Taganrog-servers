@echo off
chcp 65001 >nul
echo ========================================
echo Альтернативный метод конвертации
echo Использование Planetiler
echo ========================================
echo.

set SOURCE_FILE=source\taganrog.osm.pbf
set OUTPUT_FILE=tiles\taganrog.mbtiles

if not exist "%SOURCE_FILE%" (
    echo ОШИБКА: Файл %SOURCE_FILE% не найден!
    pause
    exit /b 1
)

echo Создание папки для тайлов...
if not exist "tiles" mkdir tiles

echo.
echo Скачивание Planetiler (если нужно)...
if not exist "planetiler.jar" (
    echo Скачивание Planetiler...
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/onthegomap/planetiler/releases/latest/download/planetiler.jar' -OutFile 'planetiler.jar'"
    if errorlevel 1 (
        echo ОШИБКА: Не удалось скачать Planetiler
        echo Скачайте вручную с https://github.com/onthegomap/planetiler/releases
        pause
        exit /b 1
    )
)

echo.
echo Проверка версии Java...
java -version 2>&1 | findstr /i "version" >nul
if errorlevel 1 (
    echo ОШИБКА: Java не найдена в PATH!
    echo Используйте Docker версию: convert-tiles.bat
    pause
    exit /b 1
)

REM Проверка версии Java (нужна Java 21+)
for /f "tokens=3" %%i in ('java -version 2^>^&1 ^| findstr /i "version"') do (
    set JAVA_VERSION=%%i
    goto :check_version
)
:check_version
echo Текущая версия Java: %JAVA_VERSION%
echo Planetiler требует Java 21 или выше
echo.
echo РЕКОМЕНДУЕТСЯ: Используйте Docker версию (convert-tiles.bat)
echo Она не требует установки Java и работает надежнее
echo.
set /p USE_DOCKER="Использовать Docker версию? (Y/N): "
if /i "%USE_DOCKER%"=="Y" (
    echo.
    echo Запуск Docker версии...
    call convert-tiles.bat
    exit /b %ERRORLEVEL%
)

echo.
echo Запуск конвертации через Java (это может занять 10-30 минут)...
echo.

java -Xmx4g -jar planetiler.jar ^
  --osm-path="%CD%\%SOURCE_FILE%" ^
  --output="%CD%\%OUTPUT_FILE%" ^
  --bounds=38.78,47.17,38.99,47.33 ^
  --minzoom=11 ^
  --maxzoom=15

if errorlevel 1 (
    echo.
    echo ОШИБКА при конвертации!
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
