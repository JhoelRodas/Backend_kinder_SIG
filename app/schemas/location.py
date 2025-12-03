from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID


class LocationBase(BaseModel):
    """Base location schema"""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = Field(None, ge=0)
    battery_level: Optional[int] = Field(None, ge=0, le=100)


class LocationCreate(LocationBase):
    """Schema for creating a new location"""
    child_id: UUID
    timestamp: Optional[datetime] = None  # Will default to current time if not provided


class LocationBatchCreate(BaseModel):
    """Schema for batch creating locations"""
    child_id: UUID
    locations: list[LocationBase] = Field(..., min_items=1, max_items=100)


class LocationResponse(LocationBase):
    """Schema for location response"""
    id: UUID
    child_id: UUID
    is_inside_area: Optional[bool] = None
    timestamp: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CurrentLocationResponse(BaseModel):
    """Schema for current location with additional context"""
    location: LocationResponse
    child_name: str
    area_name: Optional[str] = None
    is_safe: bool
