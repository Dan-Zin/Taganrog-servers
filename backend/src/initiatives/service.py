import os
import uuid
import shutil
import logging
from typing import List, Dict, Optional
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.config import settings
from src.initiatives.schemas import (
    InitiativeCreate,
    InitiativeUpdate,
    InitiativeResponse,
    InitiativeGeoJSON,
    MediaItem,
)

logger = logging.getLogger("taganrog-api")

VALID_STATUSES = {"RED", "YELLOW", "GREEN"}


def build_media_url(file_path: str) -> str:
    """Build full media URL from file path"""
    base = settings.MEDIA_URL_PREFIX.rstrip("/")
    clean_path = file_path.lstrip("/")
    return f"{base}/{clean_path}"


def fetch_media_for_initiative(db: Session, initiative_id: int) -> List[MediaItem]:
    """Fetch media items for a single initiative"""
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
    """Fetch media items for multiple initiatives"""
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


def get_street_name(db: Session, lat: float, lon: float) -> str:
    """Get street name from coordinates using PostGIS function"""
    result = db.execute(
        text("SELECT get_street_name(:lat, :lon) as street_name"),
        {"lat": lat, "lon": lon}
    )
    street_name = result.fetchone().street_name
    return street_name if street_name != "Неизвестная улица" else ""


def validate_status(status: str) -> bool:
    """Validate initiative status"""
    return status in VALID_STATUSES


def _row_to_initiative_response(row, media: List[MediaItem] = None) -> InitiativeResponse:
    """Convert database row to InitiativeResponse"""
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
        media=media or []
    )


class InitiativeService:
    """Service for initiative business logic"""

    @staticmethod
    def get_all(db: Session, status: Optional[str] = None, category: Optional[str] = None) -> List[InitiativeResponse]:
        """Get all initiatives with optional filtering"""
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

        return [
            _row_to_initiative_response(row, media_map.get(row.id, []))
            for row in rows
        ]

    @staticmethod
    def get_by_id(db: Session, initiative_id: int) -> Optional[InitiativeResponse]:
        """Get initiative by ID"""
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
            return None

        media = fetch_media_for_initiative(db, initiative_id)
        return _row_to_initiative_response(row, media)

    @staticmethod
    def get_all_geojson(db: Session, status: Optional[str] = None) -> List[InitiativeGeoJSON]:
        """Get all initiatives as GeoJSON features"""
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

        result = db.execute(text(query), params)
        rows = result.fetchall()

        return [
            InitiativeGeoJSON(
                id=row.id,
                title=row.title,
                description=row.description or "",
                status=row.status,
                category=row.category or "",
                address=row.address or "",
                geometry_json=row.geometry_json,
                author_name=row.author_name or "Гражданин",
                author_role=row.author_role or "Гражданин"
            )
            for row in rows
        ]

    @staticmethod
    def create(db: Session, initiative_data: InitiativeCreate, author_data: dict = None) -> InitiativeResponse:
        """Create new initiative"""
        # Determine address from coordinates
        address = get_street_name(db, initiative_data.lat, initiative_data.lon)

        # Insert initiative
        insert_query = """
            INSERT INTO initiatives (title, description, status, category, address, geometry, author_id, author_name, author_role)
            VALUES (:title, :description, :status, :category, :address, 
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), 
                    :author_id, :author_name, :author_role)
            RETURNING id, created_at, updated_at
        """

        author_name = initiative_data.author_name or "Гражданин"
        author_role = initiative_data.author_role or "Гражданин"

        result = db.execute(text(insert_query), {
            "title": initiative_data.title,
            "description": initiative_data.description or "",
            "status": initiative_data.status,
            "category": initiative_data.category or "",
            "address": address,
            "lat": initiative_data.lat,
            "lon": initiative_data.lon,
            "author_id": initiative_data.author_id or "",
            "author_name": author_name,
            "author_role": author_role
        })

        row = result.fetchone()
        initiative_id = row.id
        db.commit()

        return InitiativeService.get_by_id(db, initiative_id)

    @staticmethod
    def update(db: Session, initiative_id: int, initiative_data: InitiativeUpdate) -> InitiativeResponse:
        """Update existing initiative"""
        # Determine address from coordinates
        address = get_street_name(db, initiative_data.lat, initiative_data.lon)

        # Update initiative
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
            "title": initiative_data.title,
            "description": initiative_data.description or "",
            "status": initiative_data.status,
            "category": initiative_data.category or "",
            "address": address,
            "lat": initiative_data.lat,
            "lon": initiative_data.lon,
            "author_name": initiative_data.author_name or "Гражданин",
            "author_role": initiative_data.author_role or "Гражданин"
        })

        db.commit()

        return InitiativeService.get_by_id(db, initiative_id)

    @staticmethod
    def delete(db: Session, initiative_id: int) -> None:
        """Delete initiative"""
        delete_query = "DELETE FROM initiatives WHERE id = :id"
        db.execute(text(delete_query), {"id": initiative_id})
        db.commit()

    @staticmethod
    def save_media(db: Session, initiative_id: int, files: List) -> List[str]:
        """Save uploaded files for an initiative"""
        saved_files: List[str] = []

        try:
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

            for upload in files:
                ext = os.path.splitext(upload.filename or "")[1]
                safe_ext = ext if ext.startswith(".") else ""
                filename = f"{uuid.uuid4().hex}{safe_ext}"
                file_path = os.path.join(settings.UPLOAD_DIR, filename)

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

        except Exception as e:
            # Cleanup on error
            for path in saved_files:
                try:
                    os.remove(path)
                except OSError:
                    pass
            raise e

        return saved_files