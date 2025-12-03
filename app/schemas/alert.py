from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID
from app.models.alert import AlertType, AlertStatus


class AlertBase(BaseModel):
    """Base alert schema"""
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)


class AlertCreate(AlertBase):
    """Schema for creating a new alert"""
    child_id: UUID
    area_id: Optional[UUID] = None
    location_id: Optional[UUID] = None
    alert_type: AlertType


class AlertUpdate(BaseModel):
    """Schema for updating alert status"""
    status: Optional[AlertStatus] = None


class AlertResponse(AlertBase):
    """Schema for alert response"""
    id: UUID
    child_id: UUID
    area_id: Optional[UUID] = None
    location_id: Optional[UUID] = None
    alert_type: AlertType
    status: AlertStatus
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class AlertWithDetails(AlertResponse):
    """Schema for alert with child and area details"""
    child_name: str
    area_name: Optional[str] = None
    location_latitude: Optional[float] = None
    location_longitude: Optional[float] = None
