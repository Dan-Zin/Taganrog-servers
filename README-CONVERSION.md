# Конвертация OSM в MBTiles

## Файл source/taganrog.osm.pbf

В папке `source/` находится исходный файл данных OpenStreetMap для Таганрога в формате `.osm.pbf`.

## Методы конвертации

### Метод 1: Tilemaker (Docker) - Рекомендуется

**Требования:** Docker Desktop

1. Запустите скрипт:
   ```bash
   convert-tiles.bat
   ```

2. Дождитесь завершения (5-15 минут)

3. Файл `tiles/taganrog.mbtiles` будет создан автоматически

### Метод 2: Planetiler (Java)

**Требования:** Java 17+

1. Запустите скрипт:
   ```bash
   convert-tiles-alt.bat
   ```

2. Скрипт автоматически скачает Planetiler при первом запуске

3. Дождитесь завершения (10-30 минут)

### Метод 3: Ручная конвертация

Если автоматические скрипты не работают:

#### Вариант A: Использовать Tilemaker вручную

```bash
docker run --rm ^
  -v "%CD%\source:/data" ^
  -v "%CD%\tiles:/output" ^
  ghcr.io/systemed/tilemaker ^
  /data/taganrog.osm.pbf ^
  --output /output/taganrog.mbtiles ^
  --minzoom 11 ^
  --maxzoom 19
```

#### Вариант B: Использовать Tippecanoe

1. Установите Tippecanoe
2. Сначала конвертируйте PBF в GeoJSON (используя osmium или другие инструменты)
3. Затем:
   ```bash
   tippecanoe -o tiles/taganrog.mbtiles -z 19 -Z 11 taganrog.geojson
   ```

## Проверка результата

После конвертации проверьте:

1. Файл `tiles/taganrog.mbtiles` должен существовать
2. Размер файла должен быть от 10 МБ до нескольких ГБ (зависит от детализации)
3. Запустите серверы: `docker-compose up -d`
4. Проверьте Tile Server: http://localhost:8000

## Параметры конвертации

- **minzoom**: 11 (минимальный уровень зума)
- **maxzoom**: 15 (максимальный уровень зума, ограничение Planetiler)
- **bounds**: Ограничение области Таганрога (38.78,47.17,38.99,47.33 - minlon,minlat,maxlon,maxlat)

## Устранение проблем

### Ошибка: Docker не запущен
- Убедитесь, что Docker Desktop запущен
- Проверьте: `docker --version`

### Ошибка: Недостаточно памяти
- Увеличьте память для Docker (Settings → Resources → Memory)
- Рекомендуется минимум 4 ГБ

### Ошибка: Файл слишком большой
- Используйте Planetiler с параметром `--bounds` для ограничения области
- Или уменьшите `maxzoom` до 17

### Долгая конвертация
- Это нормально, конвертация может занять 10-30 минут
- Зависит от размера файла и мощности компьютера

## После конвертации

1. Убедитесь, что файл `tiles/taganrog.mbtiles` создан
2. Запустите серверы: `docker-compose up -d`
3. Проверьте работу: http://localhost:8000
