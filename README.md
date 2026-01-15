# Серверная часть - Таганрог Платформа

## Описание

Self-hosted инфраструктура для платформы территориально-контекстного электронного участия граждан.

## Компоненты

- **Nginx** - Reverse-proxy и маршрутизация
- **FastAPI Backend** - REST API для управления инициативами
- **PostgreSQL + PostGIS** - База данных с поддержкой пространственных запросов
- **Tile Server** - Отдача тайлов карты Таганрога

## Быстрый старт

### 1. Подготовка тайлов

**Вариант A: Если у вас уже есть .mbtiles файл**
- Поместите файл `taganrog.mbtiles` в папку `tiles/`

**Вариант B: Конвертация из .osm.pbf (рекомендуется)**
- Исходный файл `taganrog.osm.pbf` уже находится в папке `source/`
- Запустите конвертацию: `convert-tiles.bat`
- Дождитесь завершения (5-15 минут)
- Файл `tiles/taganrog.mbtiles` будет создан автоматически
- Подробнее: см. `README-CONVERSION.md`

### 2. Запуск

```bash
# Запуск всех сервисов
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

### 3. Проверка

- **API**: http://localhost/api/health
- **API документация**: http://localhost/api/docs
- **Tile Server**: http://localhost:8000

## Структура

```
taganrog-servers/
├── docker-compose.yml      # Конфигурация Docker Compose
├── nginx/
│   └── nginx.conf          # Конфигурация reverse-proxy
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── src/
│       └── main.py         # FastAPI приложение
├── db/
│   └── init.sql            # Инициализация PostGIS
└── tiles/                  # Папка для тайлов
    └── taganrog.mbtiles
```

## API Endpoints

### Инициативы

- `GET /api/initiatives` - получить все инициативы
- `GET /api/initiatives/{id}` - получить инициативу по ID
- `POST /api/initiatives` - создать инициативу
- `PUT /api/initiatives/{id}` - обновить инициативу
- `DELETE /api/initiatives/{id}` - удалить инициативу
- `GET /api/initiatives/geojson` - получить инициативы в формате GeoJSON

### Параметры запросов

- `status` - фильтр по статусу (RED, YELLOW, GREEN)
- `category` - фильтр по категории

## База данных

### Подключение

- **Host**: localhost (или db в Docker сети)
- **Port**: 5432
- **Database**: taganrog_db
- **User**: taganrog_user
- **Password**: taganrog_pass

### Основные таблицы

- `initiatives` - инициативы граждан
- `streets` - улицы города (для определения адреса)
- `districts` - районы города

### PostGIS функции

- `get_street_name(lat, lon)` - определение улицы по координатам
- `get_district_name(lat, lon)` - определение района по координатам

## Полезные команды

```bash
# Просмотр логов конкретного сервиса
docker-compose logs -f api
docker-compose logs -f db

# Перезапуск сервиса
docker-compose restart api

# Подключение к базе данных
docker-compose exec db psql -U taganrog_user -d taganrog_db

# Остановка и удаление всех данных
docker-compose down -v
```

## Настройка для мобильного приложения

Обновите IP адрес в мобильном приложении:

1. `app/src/main/java/com/example/taganrog_map/data/Config.kt`
2. `app/src/main/assets/taganrog_raster_style.json`

Замените `192.168.2.242` на IP вашего компьютера в локальной сети.

## Troubleshooting

### Проблемы с подключением

1. Проверьте, что все контейнеры запущены: `docker-compose ps`
2. Проверьте логи: `docker-compose logs`
3. Убедитесь, что порты не заняты другими приложениями

### Проблемы с базой данных

1. Проверьте логи: `docker-compose logs db`
2. Убедитесь, что PostGIS расширение установлено
3. Проверьте подключение: `docker-compose exec db psql -U taganrog_user -d taganrog_db`
