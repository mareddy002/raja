"""API routes for garment classification and management."""

import shutil
import uuid
from pathlib import Path
from typing import List

from fastapi import Depends, File, HTTPException, Query, UploadFile, status
from fastapi.routing import APIRouter
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.backend.config import settings
from app.backend.database import get_db
from app.backend.models import Annotation, Garment
from app.backend.schemas import (
    AnnotationCreate,
    AnnotationResponse,
    FilterValuesResponse,
    GarmentListResponse,
    GarmentResponse,
    SearchQuery,
    UploadResponse,
)
from app.backend.services import get_classifier
from app.backend.utils import ImageProcessingError, NotFoundError
from app.backend.utils.logger import logger

router = APIRouter(prefix="/api", tags=["garments"])


# ── Helper Functions ────────────────────────────────────────────────────────

def _get_garment_or_404(db: Session, garment_id: int) -> Garment:
    """Get garment by ID or raise NotFoundError."""
    garment = db.query(Garment).filter(Garment.id == garment_id).first()
    if not garment:
        raise NotFoundError("Garment", str(garment_id))
    return garment


def _garment_to_response(garment: Garment) -> GarmentResponse:
    """Convert garment model to response schema."""
    # Use dict representation to pass to Pydantic
    data = {
        'id': garment.id,
        'filename': garment.filename,
        'image_path': garment.image_path,
        'garment_type': garment.garment_type,
        'style': garment.style,
        'material': garment.material,
        'color': garment.color,
        'color_palette': garment.color_palette,
        'pattern': garment.pattern,
        'season': garment.season,
        'occasion': garment.occasion,
        'consumer_profile': garment.consumer_profile,
        'trend_notes': garment.trend_notes,
        'location_context': garment.location_context,
        'description': garment.description,
        'created_at': garment.created_at,
        'updated_at': garment.updated_at,
        'annotations': [
            AnnotationResponse.from_orm(a) for a in (garment.annotations or [])
        ]
    }
    return GarmentResponse.model_validate(data)


# ── POST /api/upload ────────────────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and classify a garment image",
    responses={
        201: {"description": "Image uploaded and classified successfully"},
        400: {"description": "Invalid image or file type"},
        500: {"description": "Classification or processing error"},
    }
)
async def upload_image(
    file: UploadFile = File(..., description="Garment image file"),
    db: Session = Depends(get_db)
):
    """
    Upload a garment image and automatically classify it using GPT-4o-mini.

    The image is processed to extract:
    - Garment type, style, material, color, pattern
    - Season, occasion, consumer profile
    - Trend notes and location context
    - Natural language description

    Returns the uploaded image metadata and classification data.
    """
    logger.info(f"Upload request received", extra={"file_name": file.filename})

    # Validate file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        logger.warning(
            f"Invalid file type uploaded",
            extra={"file_name": file.filename, "ext": ext}
        )
        raise ImageProcessingError(
            f"Unsupported file type: {ext}",
            {"allowed": list(settings.ALLOWED_IMAGE_EXTENSIONS)}
        )

    # Generate unique filename
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.IMAGES_DIR / unique_name

    try:
        # Save uploaded file
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"File saved", extra={"path": str(dest_path)})

        # Classify image
        classifier = get_classifier()
        classification = classifier.classify_image(str(dest_path))

        # Store in database
        garment = Garment(
            filename=file.filename,
            image_path=unique_name,
            garment_type=classification.garment_type,
            style=classification.style,
            material=classification.material,
            color=classification.color,
            color_palette=classification.color_palette,
            pattern=classification.pattern,
            season=classification.season,
            occasion=classification.occasion,
            consumer_profile=classification.consumer_profile,
            trend_notes=classification.trend_notes,
            location_context=classification.location_context,
            description=classification.description,
            raw_json=classification.model_dump_json(),
        )

        db.add(garment)
        db.commit()
        db.refresh(garment)

        logger.info(
            "Garment stored in database",
            extra={"garment_id": garment.id, "type": classification.garment_type}
        )

        return UploadResponse(
            id=garment.id,
            image_path=unique_name,
            classification=classification
        )

    except Exception as e:
        # Cleanup file on error
        dest_path.unlink(missing_ok=True)
        db.rollback()
        logger.error(f"Upload failed: {str(e)}", extra={"file_name": file.filename})
        raise


# ── GET /api/all ───────────────────────────────────────────────────────────

@router.get(
    "/all",
    response_model=GarmentListResponse,
    summary="List all garments",
    responses={200: {"description": "List of all garments"}}
)
def get_all_garments(
    limit: int = Query(100, ge=1, le=500, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: Session = Depends(get_db)
):
    """
    Retrieve all garments in the collection with pagination.

    Includes AI-generated metadata and user annotations.
    Results are ordered by most recently uploaded first.
    """
    logger.info("Get all garments request", extra={"limit": limit, "offset": offset})

    # Get total count
    total = db.query(func.count(Garment.id)).scalar()

    # Query garments
    garments = db.query(Garment).order_by(Garment.created_at.desc()).limit(limit).offset(offset).all()

    return GarmentListResponse(
        items=[_garment_to_response(g) for g in garments],
        total=total,
        limit=limit,
        offset=offset
    )


# ── GET /api/search ────────────────────────────────────────────────────────

@router.get(
    "/search",
    response_model=GarmentListResponse,
    summary="Search and filter garments",
    responses={200: {"description": "Search results"}}
)
def search_garments(
    q: str = Query(None, description="Full-text search query"),
    garment_type: str = Query(None, description="Filter by garment type"),
    style: str = Query(None, description="Filter by style"),
    color: str = Query(None, description="Filter by color"),
    material: str = Query(None, description="Filter by material"),
    pattern: str = Query(None, description="Filter by pattern"),
    season: str = Query(None, description="Filter by season"),
    occasion: str = Query(None, description="Filter by occasion"),
    limit: int = Query(100, ge=1, le=500, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: Session = Depends(get_db)
):
    """
    Search and filter garments by multiple criteria.

    Supports:
    - Full-text search across descriptions and tags
    - Filtering by garment attributes (type, style, color, etc.)
    - Pagination with limit and offset

    Query builder uses AND logic (all filters must match).
    """
    logger.info(
        "Search request",
        extra={
            "q": q,
            "filters": {
                "garment_type": garment_type,
                "style": style,
                "color": color,
                "season": season
            }
        }
    )

    query = db.query(Garment)

    # Full-text search
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                Garment.description.ilike(search_term),
                Garment.garment_type.ilike(search_term),
                Garment.style.ilike(search_term),
                Garment.color.ilike(search_term),
                Garment.material.ilike(search_term),
                Garment.trend_notes.ilike(search_term),
            )
        )

    # Attribute filters (AND logic)
    filters = {
        "garment_type": garment_type,
        "style": style,
        "color": color,
        "material": material,
        "pattern": pattern,
        "season": season,
        "occasion": occasion,
    }

    for field, value in filters.items():
        if value:
            query = query.filter(getattr(Garment, field) == value)

    # Count total before pagination
    total = query.count()

    # Apply pagination
    results = query.order_by(Garment.created_at.desc()).limit(limit).offset(offset).all()

    return GarmentListResponse(
        items=[_garment_to_response(g) for g in results],
        total=total,
        limit=limit,
        offset=offset
    )


# ── GET /api/filters ───────────────────────────────────────────────────────

@router.get(
    "/filters",
    response_model=FilterValuesResponse,
    summary="Get available filter values",
    responses={200: {"description": "Available filter values from database"}}
)
def get_filter_values(db: Session = Depends(get_db)):
    """
    Retrieve all unique values for filter fields from the database.

    This endpoint returns the set of all available values for each
    filterable garment attribute, dynamically generated from stored data.

    Useful for populating filter dropdowns in the frontend.
    """
    logger.info("Get filter values request")

    query_base = db.query(Garment)

    garment_types = [r[0] for r in query_base.with_entities(Garment.garment_type).distinct() if r[0]]
    styles = [r[0] for r in query_base.with_entities(Garment.style).distinct() if r[0]]
    colors = [r[0] for r in query_base.with_entities(Garment.color).distinct() if r[0]]
    materials = [r[0] for r in query_base.with_entities(Garment.material).distinct() if r[0]]
    patterns = [r[0] for r in query_base.with_entities(Garment.pattern).distinct() if r[0]]
    seasons = [r[0] for r in query_base.with_entities(Garment.season).distinct() if r[0]]
    occasions = [r[0] for r in query_base.with_entities(Garment.occasion).distinct() if r[0]]

    return FilterValuesResponse(
        garment_types=sorted(garment_types),
        styles=sorted(styles),
        colors=sorted(colors),
        materials=sorted(materials),
        patterns=sorted(patterns),
        seasons=sorted(seasons),
        occasions=sorted(occasions),
    )


# ── GET /api/garment/{id} ──────────────────────────────────────────────────

@router.get(
    "/garment/{garment_id}",
    response_model=GarmentResponse,
    summary="Get garment details",
    responses={
        200: {"description": "Garment details with annotations"},
        404: {"description": "Garment not found"},
    }
)
def get_garment(garment_id: int, db: Session = Depends(get_db)):
    """Retrieve detailed information for a specific garment including annotations."""
    logger.info(f"Get garment request", extra={"garment_id": garment_id})

    garment = _get_garment_or_404(db, garment_id)
    return _garment_to_response(garment)


# ── POST /api/annotate ─────────────────────────────────────────────────────

@router.post(
    "/annotate/{garment_id}",
    response_model=AnnotationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add annotation to garment",
    responses={
        201: {"description": "Annotation created"},
        404: {"description": "Garment not found"},
    }
)
def add_annotation(
    garment_id: int,
    annotation_data: AnnotationCreate,
    db: Session = Depends(get_db)
):
    """
    Add tags and notes to a garment.

    User-generated annotations are stored separately from AI-generated
    metadata to maintain clear distinction between automated and manual input.
    """
    logger.info(f"Add annotation request", extra={"garment_id": garment_id})

    garment = _get_garment_or_404(db, garment_id)

    annotation = Annotation(
        garment_id=garment_id,
        tags=annotation_data.tags,
        notes=annotation_data.notes,
    )

    db.add(annotation)
    db.commit()
    db.refresh(annotation)

    logger.info(f"Annotation created", extra={"annotation_id": annotation.id})

    return AnnotationResponse.from_orm(annotation)


# ── GET /api/garment/{id}/annotations ──────────────────────────────────────

@router.get(
    "/garment/{garment_id}/annotations",
    response_model=List[AnnotationResponse],
    summary="Get garment annotations",
    responses={
        200: {"description": "List of annotations"},
        404: {"description": "Garment not found"},
    }
)
def get_garment_annotations(garment_id: int, db: Session = Depends(get_db)):
    """Retrieve all annotations for a specific garment."""
    logger.info(f"Get annotations request", extra={"garment_id": garment_id})

    garment = _get_garment_or_404(db, garment_id)

    return [AnnotationResponse.from_orm(a) for a in garment.annotations]


# ── DELETE /api/garment/{id} ──────────────────────────────────────────────

@router.delete(
    "/garment/{garment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete garment (soft delete)",
    responses={
        204: {"description": "Garment deleted"},
        404: {"description": "Garment not found"},
    }
)
def delete_garment(garment_id: int, db: Session = Depends(get_db)):
    """
    Soft delete a garment and its associated annotations.

    The record remains in the database but is marked as deleted.
    This allows for data recovery and audit trails.
    """
    logger.info(f"Delete garment request", extra={"garment_id": garment_id})

    garment = _get_garment_or_404(db, garment_id)

    garment.is_deleted = 1
    db.commit()

    logger.info(f"Garment deleted", extra={"garment_id": garment_id})
