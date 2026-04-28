"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ── Garment Classification Response ──────────────────────────────────────────

class ClassificationData(BaseModel):
    """AI-generated classification data from GPT-4o-mini following professional fashion expert guidelines."""

    garment_type: str = Field(..., description="Type of garment (Dress, Shirt, T-shirt, Blouse, Skirt, Jeans, Trousers, Shorts, Jacket, Coat, Blazer, Sweater, Hoodie, Suit, Jumpsuit)")
    style: str = Field(..., description="Style classification (Casual, Formal, Business, Streetwear, Bohemian, Vintage, Minimalist, Chic, Sporty, Ethnic, Modern)")
    material: str = Field(..., description="Material composition (Cotton, Silk, Denim, Leather, Wool, Linen, Polyester, Satin, Chiffon, Velvet, Knit)")
    color: str = Field(..., description="Primary color or combination")
    color_palette: str = Field(..., description="Color palette type (Monochrome, Pastel, Neutral, Earth tones, Bright, Muted, Warm tones, Cool tones)")
    pattern: str = Field(..., description="Pattern type (Solid, Striped, Checked, Plaid, Floral, Polka dots, Animal print, Geometric, Graphic)")
    season: str = Field(..., description="Appropriate season(s) (Spring, Summer, Autumn, Winter, All-season)")
    occasion: str = Field(..., description="Suitable occasions (Casual, Formal, Party, Wedding, Office, Travel, Beach, Sports)")
    consumer_profile: str = Field(..., description="Target demographic (Men, Women, Unisex, Kids)")
    trend_notes: str = Field(..., description="Trend analysis - fit type and style trends (Oversized fit, Slim fit, Relaxed fit, Minimalist, Vintage revival, Street style, Sustainable fashion)")
    location_context: str = Field(..., description="Contextual location (Urban, Streetwear, Runway, Beach, Office, Indoor, Outdoor, Unknown)")
    description: str = Field(..., description="1-2 sentence natural language description mentioning key visible features")

    class Config:
        json_schema_extra = {
            "example": {
                "garment_type": "dress",
                "style": "casual",
                "material": "cotton",
                "color": "white floral",
                "color_palette": "neutral",
                "pattern": "floral",
                "season": "summer",
                "occasion": "casual",
                "consumer_profile": "women",
                "trend_notes": "relaxed fit",
                "location_context": "urban",
                "description": "A white cotton dress with floral pattern, perfect for summer casual occasions."
            }
        }


# ── Annotation Schemas ───────────────────────────────────────────────────────

class AnnotationCreate(BaseModel):
    """Request schema for creating an annotation."""

    tags: Optional[str] = Field(None, description="Comma-separated tags")
    notes: Optional[str] = Field(None, description="Designer notes")

    @field_validator("tags", "notes", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        """Convert empty strings to None."""
        if isinstance(v, str) and not v.strip():
            return None
        return v


class AnnotationResponse(BaseModel):
    """Response schema for annotation."""

    id: int = Field(..., description="Annotation ID")
    garment_id: int = Field(..., description="Associated garment ID")
    tags: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Garment Schemas ──────────────────────────────────────────────────────────

class GarmentResponse(BaseModel):
    """Response schema for a garment with full details."""

    id: int = Field(..., description="Garment ID")
    filename: str = Field(..., description="Original filename")
    image_path: str = Field(..., description="Stored image path")
    garment_type: Optional[str] = None
    style: Optional[str] = None
    material: Optional[str] = None
    color: Optional[str] = None
    color_palette: Optional[str] = None
    pattern: Optional[str] = None
    season: Optional[str] = None
    occasion: Optional[str] = None
    consumer_profile: Optional[str] = None
    trend_notes: Optional[str] = None
    location_context: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    annotations: List[AnnotationResponse] = []

    class Config:
        from_attributes = True


class GarmentListResponse(BaseModel):
    """Response schema for list of garments with pagination."""

    items: List[GarmentResponse] = Field(..., description="List of garments")
    total: int = Field(..., description="Total count of garments")
    limit: int = Field(..., description="Items per page")
    offset: int = Field(..., description="Current offset")

    @property
    def has_more(self) -> bool:
        """Check if there are more items."""
        return (self.offset + len(self.items)) < self.total


# ── Upload Response ──────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    """Response schema for image upload endpoint."""

    id: int = Field(..., description="New garment ID")
    image_path: str = Field(..., description="Path to stored image")
    classification: ClassificationData = Field(..., description="AI classification")
    message: str = Field(default="Image uploaded and classified successfully")

    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "image_path": "abc123def456.jpg",
                "classification": {
                    "garment_type": "dress",
                    "style": "casual",
                    "material": "cotton",
                    "color": "white",
                    "pattern": "solid",
                    "season": "summer",
                    "occasion": "casual",
                    "consumer_profile": "young professionals",
                    "trend_notes": "eco-friendly",
                    "location_context": "urban",
                    "description": "Simple white cotton dress."
                },
                "message": "Image uploaded and classified successfully"
            }
        }


# ── Search Query Schema ──────────────────────────────────────────────────────

class SearchQuery(BaseModel):
    """Request schema for search endpoint with filters."""

    q: Optional[str] = Field(None, description="Full-text search query")
    garment_type: Optional[str] = Field(None, description="Filter by garment type")
    style: Optional[str] = Field(None, description="Filter by style")
    color: Optional[str] = Field(None, description="Filter by color")
    material: Optional[str] = Field(None, description="Filter by material")
    pattern: Optional[str] = Field(None, description="Filter by pattern")
    season: Optional[str] = Field(None, description="Filter by season")
    occasion: Optional[str] = Field(None, description="Filter by occasion")
    limit: int = Field(100, ge=1, le=500, description="Results per page")
    offset: int = Field(0, ge=0, description="Pagination offset")

    @field_validator("q", mode="before")
    @classmethod
    def empty_search_to_none(cls, v):
        """Convert empty search strings to None."""
        if isinstance(v, str) and not v.strip():
            return None
        return v


# ── Filter Values Response ───────────────────────────────────────────────────

class FilterValuesResponse(BaseModel):
    """Response schema for available filter values."""

    garment_types: List[str] = Field(..., description="Available garment types")
    styles: List[str] = Field(..., description="Available styles")
    colors: List[str] = Field(..., description="Available colors")
    materials: List[str] = Field(..., description="Available materials")
    patterns: List[str] = Field(..., description="Available patterns")
    seasons: List[str] = Field(..., description="Available seasons")
    occasions: List[str] = Field(..., description="Available occasions")


# ── Error Response ───────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standard error response schema."""

    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    status_code: int = Field(..., description="HTTP status code")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details")

    class Config:
        json_schema_extra = {
            "example": {
                "error_code": "VALIDATION_ERROR",
                "message": "Invalid image file",
                "status_code": 400,
                "details": {"reason": "Unsupported file type"}
            }
        }
