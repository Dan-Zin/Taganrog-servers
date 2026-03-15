import json
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from src.database import get_db
from src.initiatives import schemas, service as initiative_service
from src.initiatives.schemas import InitiativeResponse, InitiativeGeoJSON
from src.exceptions import InitiativeNotFoundException, InvalidStatusException

logger = logging.getLogger("taganrog-api")

router = APIRouter(prefix="/initiatives", tags=["Initiatives"])


@router.get("", response_model=List[InitiativeResponse])
async def get_initiatives(
    status: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get all initiatives with optional filtering by status and category.
    """
    return initiative_service.InitiativeService.get_all(db, status, category)


@router.get("/geojson")
async def get_initiatives_geojson(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get all initiatives in GeoJSON format for map display.
    """
    initiatives = initiative_service.InitiativeService.get_all_geojson(db, status)
    
    features = []
    for item in initiatives:
        features.append({
            "type": "Feature",
            "id": item.id,
            "geometry": json.loads(item.geometry_json),
            "properties": {
                "id": item.id,
                "title": item.title,
                "description": item.description,
                "status": item.status,
                "category": item.category,
                "address": item.address,
                "author_name": item.author_name,
                "author_role": item.author_role
            }
        })

    return {
        "type": "FeatureCollection",
        "features": features
    }


@router.get("/{initiative_id}", response_model=InitiativeResponse)
async def get_initiative(
    initiative_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a single initiative by ID.
    """
    initiative = initiative_service.InitiativeService.get_by_id(db, initiative_id)
    if not initiative:
        raise InitiativeNotFoundException(initiative_id)
    return initiative


@router.post("", response_model=InitiativeResponse, status_code=201)
async def create_initiative(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Create a new initiative (multipart: JSON + files).
    """
    form = await request.form()
    logger.info("Multipart keys: %s", [key for key, _ in form.multi_items()])

    # Extract initiative JSON from form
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

    # Handle author data from payload
    if "author" in payload and not payload.get("author_name"):
        author = payload.get("author")
        if isinstance(author, dict):
            payload.setdefault("author_id", author.get("id", ""))
            payload.setdefault("author_name", author.get("name", ""))
            payload.setdefault("author_role", author.get("role", ""))
        else:
            payload.setdefault("author_name", str(author))

    # Validate and create initiative
    initiative_data = schemas.InitiativeCreate.model_validate(payload)

    # Validate status
    if not initiative_service.validate_status(initiative_data.status):
        raise InvalidStatusException()

    # Create initiative
    created_initiative = initiative_service.InitiativeService.create(db, initiative_data)

    # Handle file uploads
    files_list = []
    for key, value in form.multi_items():
        if key == "initiative":
            continue
        if hasattr(value, "filename") and hasattr(value, "file"):
            files_list.append(value)

    if files_list:
        logger.info("Incoming files: %s", len(files_list))
        try:
            initiative_service.InitiativeService.save_media(db, created_initiative.id, files_list)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.exception("Failed to save media files")
            raise HTTPException(status_code=500, detail="Failed to save media files")
        finally:
            for upload in files_list:
                await upload.close()

    # Return created initiative
    return initiative_service.InitiativeService.get_by_id(db, created_initiative.id)


@router.put("/{initiative_id}", response_model=InitiativeResponse)
async def update_initiative(
    initiative_id: int,
    initiative: schemas.InitiativeUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing initiative.
    """
    # Check if initiative exists
    existing = initiative_service.InitiativeService.get_by_id(db, initiative_id)
    if not existing:
        raise InitiativeNotFoundException(initiative_id)

    # Validate status
    if not initiative_service.validate_status(initiative.status):
        raise InvalidStatusException()

    return initiative_service.InitiativeService.update(db, initiative_id, initiative)


@router.delete("/{initiative_id}")
async def delete_initiative(
    initiative_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete an initiative.
    """
    # Check if initiative exists
    existing = initiative_service.InitiativeService.get_by_id(db, initiative_id)
    if not existing:
        raise InitiativeNotFoundException(initiative_id)

    initiative_service.InitiativeService.delete(db, initiative_id)

    return {"message": "Initiative deleted successfully"}