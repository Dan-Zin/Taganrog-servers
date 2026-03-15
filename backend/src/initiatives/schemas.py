from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class MediaItem(BaseModel):
    """Media item schema"""
    url: str
    media_type: str


class InitiativeCreate(BaseModel):
    """Schema for creating a new initiative"""
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = ""
    status: str = Field(default="RED", pattern="^(RED|YELLOW|GREEN)$")
    category: Optional[str] = ""
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    author_id: Optional[str] = ""
    author_name: Optional[str] = "Гражданин"
    author_role: Optional[str] = "Гражданин"


class InitiativeUpdate(BaseModel):
    """Schema for updating an initiative"""
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = ""
    status: str = Field(pattern="^(RED|YELLOW|GREEN)$")
    category: Optional[str] = ""
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    author_name: Optional[str] = "Гражданин"
    author_role: Optional[str] = "Гражданин"


class InitiativeResponse(BaseModel):
    """Schema for initiative response"""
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


class InitiativeGeoJSON(BaseModel):
    """Schema for GeoJSON response"""
    id: int
    title: str
    description: str
    status: str
    category: str
    address: str
    geometry_json: str
    author_name: str
    author_role: str