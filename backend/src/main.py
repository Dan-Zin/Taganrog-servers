from __future__ import annotations

from fastapi import FastAPI, HTTPException, Depends, UploadFile, Request
from starlette.datastructures import UploadFile as StarletteUploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import os
import json
import uuid
import shutil
import logging
from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
# shapely не используется напрямую, импорт удален для совместимости

ROOT_PATH = os.getenv("ROOT_PATH", "")
app = FastAPI(title="Taganrog Platform API", version="1.0.0", root_path=ROOT_PATH)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("taganrog-api")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    form_keys = []
    try:
        form = await request.form()
        form_keys = list(form.keys())
    except Exception:
        logger.exception("Failed to read form data for validation error")

    logger.warning(
        "Validation error on %s: %s; form_keys=%s; content_type=%s",
        request.url.path,
        exc.errors(),
        form_keys,
        request.headers.get("content-type")
    )
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://taganrog_user:taganrog_pass@db:5432/taganrog_db")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/app/uploads")
MEDIA_URL_PREFIX = os.getenv("MEDIA_URL_PREFIX", "/media/")


def ensure_media_table():
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS initiative_media (
                id SERIAL PRIMARY KEY,
                initiative_id INT NOT NULL REFERENCES initiatives(id) ON DELETE CASCADE,
                file_path TEXT NOT NULL,
                media_type VARCHAR(100) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_initiative_media_initiative_id
            ON initiative_media (initiative_id);
        """))


ensure_media_table()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def build_media_url(file_path: str) -> str:
    base = MEDIA_URL_PREFIX.rstrip("/")
    clean_path = file_path.lstrip("/")
    return f"{base}/{clean_path}"


def fetch_media_for_initiative(db: Session, initiative_id: int) -> List[MediaItem]:
    rows = db.execute(
        text("""
            SELECT file_path, media_type
            FROM initiative_media
            WHERE initiative_id = :id
            ORDER BY id
        """),
        {"id": initiative_id}
    ).fetchall()
    return [
        MediaItem(url=build_media_url(row.file_path), media_type=row.media_type)
        for row in rows
    ]


def fetch_media_for_initiatives(db: Session, initiative_ids: List[int]) -> Dict[int, List[MediaItem]]:
    if not initiative_ids:
        return {}
    rows = db.execute(
        text("""
            SELECT initiative_id, file_path, media_type
            FROM initiative_media
            WHERE initiative_id = ANY(:ids)
            ORDER BY id
        """),
        {"ids": initiative_ids}
    ).fetchall()
    grouped: Dict[int, List[MediaItem]] = {}
    for row in rows:
        grouped.setdefault(row.initiative_id, []).append(
            MediaItem(url=build_media_url(row.file_path), media_type=row.media_type)
        )
    return grouped


# Pydantic Models
class InitiativeCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    status: str = "RED"  # RED, YELLOW, GREEN
    category: Optional[str] = ""
    lat: float
    lon: float
    author_id: Optional[str] = ""
    author_name: Optional[str] = "Гражданин"
    author_role: Optional[str] = "Гражданин"


class MediaItem(BaseModel):
    url: str
    media_type: str


class InitiativeResponse(BaseModel):
    id: int
    title: str
    description: str
    status: str
    category: str
    address: str
    lat: float
    lon: float
    author_name: str
    author_role: str
    created_at: datetime
    updated_at: datetime
    media: List[MediaItem] = []

    class Config:
        from_attributes = True


@app.get("/")
async def root():
    return {"message": "Taganrog Platform API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/initiatives", response_model=List[InitiativeResponse])
async def get_initiatives(
    status: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить все инициативы с возможностью фильтрации"""
    query = """
        SELECT 
            id, title, description, status, category, address,
            ST_Y(geometry::geometry) as lat,
            ST_X(geometry::geometry) as lon,
            author_name, author_role, created_at, updated_at
        FROM initiatives
        WHERE 1=1
    """
    params = {}
    
    if status:
        query += " AND status = :status"
        params["status"] = status
    
    if category:
        query += " AND category = :category"
        params["category"] = category
    
    query += " ORDER BY created_at DESC"
    
    result = db.execute(text(query), params)
    rows = result.fetchall()
    media_map = fetch_media_for_initiatives(db, [row.id for row in rows])

    initiatives = []
    for row in rows:
        initiatives.append(InitiativeResponse(
            id=row.id,
            title=row.title,
            description=row.description or "",
            status=row.status,
            category=row.category or "",
            address=row.address or "",
            lat=float(row.lat),
            lon=float(row.lon),
            author_name=row.author_name or "Гражданин",
            author_role=row.author_role or "Гражданин",
            created_at=row.created_at,
            updated_at=row.updated_at,
            media=media_map.get(row.id, [])
        ))
    
    return initiatives


@app.get("/initiatives/{initiative_id}", response_model=InitiativeResponse)
async def get_initiative(initiative_id: int, db: Session = Depends(get_db)):
    """Получить инициативу по ID"""
    query = """
        SELECT 
            id, title, description, status, category, address,
            ST_Y(geometry::geometry) as lat,
            ST_X(geometry::geometry) as lon,
            author_name, author_role, created_at, updated_at
        FROM initiatives
        WHERE id = :id
    """
    
    result = db.execute(text(query), {"id": initiative_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Initiative not found")
    media = fetch_media_for_initiative(db, initiative_id)

    return InitiativeResponse(
        id=row.id,
        title=row.title,
        description=row.description or "",
        status=row.status,
        category=row.category or "",
        address=row.address or "",
        lat=float(row.lat),
        lon=float(row.lon),
        author_name=row.author_name or "Гражданин",
        author_role=row.author_role or "Гражданин",
        created_at=row.created_at,
        updated_at=row.updated_at,
        media=media
    )


@app.post("/initiatives", response_model=InitiativeResponse)
async def create_initiative(
    request: Request,
    db: Session = Depends(get_db)
):
    """Создать новую инициативу (multipart: JSON + файлы)"""
    form = await request.form()
    logger.info("Multipart keys: %s", [key for key, _ in form.multi_items()])
    for key, value in form.multi_items():
        logger.info(
            "Multipart item: key=%s type=%s filename=%s",
            key,
            type(value),
            getattr(value, "filename", None)
        )
    initiative_value = form.get("initiative")
    raw_initiative = None
    if isinstance(initiative_value, UploadFile):
        raw_initiative = (await initiative_value.read()).decode("utf-8")
        await initiative_value.close()
    elif isinstance(initiative_value, str):
        raw_initiative = initiative_value

    if raw_initiative is None:
        raise HTTPException(status_code=400, detail="initiative is required")

    logger.info("Create initiative: payload_size=%s bytes", len(raw_initiative))
    try:
        payload = json.loads(raw_initiative)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid initiative JSON")

    if "author" in payload and not payload.get("author_name"):
        author = payload.get("author")
        if isinstance(author, dict):
            payload.setdefault("author_id", author.get("id", ""))
            payload.setdefault("author_name", author.get("name", ""))
            payload.setdefault("author_role", author.get("role", ""))
        else:
            payload.setdefault("author_name", str(author))

    initiative_obj = InitiativeCreate.model_validate(payload)
    logger.info(
        "Initiative fields: title=%s status=%s lat=%s lon=%s",
        initiative_obj.title,
        initiative_obj.status,
        initiative_obj.lat,
        initiative_obj.lon
    )

    # Валидация статуса
    if initiative_obj.status not in ["RED", "YELLOW", "GREEN"]:
        raise HTTPException(status_code=400, detail="Status must be RED, YELLOW, or GREEN")

    # Определение адреса через PostGIS функцию
    address_query = """
        SELECT get_street_name(:lat, :lon) as street_name
    """
    address_result = db.execute(text(address_query), {
        "lat": initiative_obj.lat,
        "lon": initiative_obj.lon
    })
    street_name = address_result.fetchone().street_name

    # Формирование адреса
    address = street_name if street_name != "Неизвестная улица" else ""

    # Вставка инициативы
    insert_query = """
        INSERT INTO initiatives (title, description, status, category, address, geometry, author_id, author_name, author_role)
        VALUES (:title, :description, :status, :category, :address, 
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), 
                :author_id, :author_name, :author_role)
        RETURNING id, created_at, updated_at
    """

    result = db.execute(text(insert_query), {
        "title": initiative_obj.title,
        "description": initiative_obj.description or "",
        "status": initiative_obj.status,
        "category": initiative_obj.category or "",
        "address": address,
        "lat": initiative_obj.lat,
        "lon": initiative_obj.lon,
        "author_id": initiative_obj.author_id or "",
        "author_name": initiative_obj.author_name or "Гражданин",
        "author_role": initiative_obj.author_role or "Гражданин"
    })

    row = result.fetchone()
    initiative_id = row.id

    saved_files: List[str] = []
    files_list: List[UploadFile] = []
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        for key, value in form.multi_items():
            if key == "initiative":
                continue
            if isinstance(value, (UploadFile, StarletteUploadFile)) or (
                hasattr(value, "filename") and hasattr(value, "file")
            ):
                files_list.append(value)
        logger.info("Incoming files: %s", len(files_list))
        for upload in files_list:
            ext = os.path.splitext(upload.filename or "")[1]
            safe_ext = ext if ext.startswith(".") else ""
            filename = f"{uuid.uuid4().hex}{safe_ext}"
            file_path = os.path.join(UPLOAD_DIR, filename)
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(upload.file, buffer)
            saved_files.append(file_path)

            media_type = upload.content_type or "application/octet-stream"
            logger.info("Saved file %s (%s)", filename, media_type)
            db.execute(text("""
                INSERT INTO initiative_media (initiative_id, file_path, media_type)
                VALUES (:initiative_id, :file_path, :media_type)
            """), {
                "initiative_id": initiative_id,
                "file_path": filename,
                "media_type": media_type
            })
    except Exception:
        db.rollback()
        for path in saved_files:
            try:
                os.remove(path)
            except OSError:
                pass
        raise
    finally:
        for upload in files_list:
            await upload.close()

    db.commit()

    # Получаем созданную инициативу
    return await get_initiative(initiative_id, db)


@app.put("/initiatives/{initiative_id}", response_model=InitiativeResponse)
async def update_initiative(
    initiative_id: int,
    initiative: InitiativeCreate,
    db: Session = Depends(get_db)
):
    """Обновить инициативу"""
    # Проверка существования
    existing = await get_initiative(initiative_id, db)
    
    # Валидация статуса
    if initiative.status not in ["RED", "YELLOW", "GREEN"]:
        raise HTTPException(status_code=400, detail="Status must be RED, YELLOW, or GREEN")
    
    # Определение адреса
    address_query = """
        SELECT get_street_name(:lat, :lon) as street_name
    """
    address_result = db.execute(text(address_query), {
        "lat": initiative.lat,
        "lon": initiative.lon
    })
    street_name = address_result.fetchone().street_name
    address = street_name if street_name != "Неизвестная улица" else ""
    
    # Обновление
    update_query = """
        UPDATE initiatives
        SET title = :title,
            description = :description,
            status = :status,
            category = :category,
            address = :address,
            geometry = ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
            author_name = :author_name,
            author_role = :author_role
        WHERE id = :id
    """
    
    db.execute(text(update_query), {
        "id": initiative_id,
        "title": initiative.title,
        "description": initiative.description or "",
        "status": initiative.status,
        "category": initiative.category or "",
        "address": address,
        "lat": initiative.lat,
        "lon": initiative.lon,
        "author_name": initiative.author_name or "Гражданин",
        "author_role": initiative.author_role or "Гражданин"
    })
    
    db.commit()
    
    return await get_initiative(initiative_id, db)


@app.delete("/initiatives/{initiative_id}")
async def delete_initiative(initiative_id: int, db: Session = Depends(get_db)):
    """Удалить инициативу"""
    # Проверка существования
    await get_initiative(initiative_id, db)
    
    delete_query = "DELETE FROM initiatives WHERE id = :id"
    db.execute(text(delete_query), {"id": initiative_id})
    db.commit()
    
    return {"message": "Initiative deleted successfully"}


@app.get("/initiatives/geojson")
async def get_initiatives_geojson(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить инициативы в формате GeoJSON для карты"""
    query = """
        SELECT 
            id, title, description, status, category, address,
            ST_AsGeoJSON(geometry) as geometry_json,
            author_name, author_role
        FROM initiatives
        WHERE 1=1
    """
    params = {}
    
    if status:
        query += " AND status = :status"
        params["status"] = status
    
    query += " ORDER BY created_at DESC"
    
    result = db.execute(text(query), params)
    rows = result.fetchall()
    
    features = []
    for row in rows:
        import json
        geom = json.loads(row.geometry_json)
        features.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": str(row.id),
                "title": row.title,
                "status": row.status,
                "category": row.category or "",
                "address": row.address or ""
            }
        })
    
    return {
        "type": "FeatureCollection",
        "features": features
    }
