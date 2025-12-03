from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID


class CoordinatePoint(BaseModel):
    """Schema for a single coordinate point (longitude, latitude)"""
    longitude: float = Field(..., ge=-180, le=180)
    latitude: float = Field(..., ge=-90, le=90)


class PolygonCoordinates(BaseModel):
    """Schema for polygon coordinates (array of coordinate arrays)"""
    coordinates: List[List[List[float]]]  # GeoJSON polygon format


class MonitoringAreaBase(BaseModel):
    """Base monitoring area schema"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    address: Optional[str] = Field(None, max_length=500)


class MonitoringAreaCreate(MonitoringAreaBase):
    """Schema for creating a new monitoring area"""
    # Polygon coordinates in GeoJSON format
    # [[lng1, lat1], [lng2, lat2], ...]
    polygon_coordinates: List[List[float]] = Field(..., min_items=3)


class MonitoringAreaUpdate(BaseModel):
    """Schema for updating monitoring area"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    address: Optional[str] = Field(None, max_length=500)
    polygon_coordinates: Optional[List[List[float]]] = Field(None, min_items=3)
    is_active: Optional[bool] = None


class MonitoringAreaResponse(MonitoringAreaBase):
    """Schema for monitoring area response"""
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    # Return geometry as GeoJSON
    geometry: Optional[dict] = None
    
    model_config = ConfigDict(from_attributes=True)


class ChildAreaAssignmentBase(BaseModel):
    """Base schema for child-area assignment"""
    child_id: UUID
    area_id: UUID
    start_date: date
    end_date: Optional[date] = None


class ChildAreaAssignmentCreate(ChildAreaAssignmentBase):
    """Schema for creating a child-area assignment"""
    pass


class ChildAreaAssignmentResponse(ChildAreaAssignmentBase):
    """Schema for child-area assignment response"""
    id: UUID
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
