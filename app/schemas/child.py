from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, date
from uuid import UUID


class ChildBase(BaseModel):
    """Base child schema with common fields"""
    full_name: str = Field(..., min_length=1, max_length=255)
    birth_date: Optional[date] = None
    device_id: Optional[str] = Field(None, max_length=255)
    photo_url: Optional[str] = Field(None, max_length=6000)


class ChildCreate(ChildBase):
    """Schema for creating a new child"""
    user_id: Optional[UUID] = Field(None, description="ID del usuario al que se vinculará el niño. Si no se proporciona, se usará el usuario autenticado.")


class ChildUpdate(BaseModel):
    """Schema for updating child information"""
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    birth_date: Optional[date] = None
    device_id: Optional[str] = Field(None, max_length=255)
    photo_url: Optional[str] = Field(None, max_length=6000)
    is_active: Optional[bool] = None
    user_id: Optional[UUID] = Field(None, description="ID del usuario al que se vinculará el niño")


class ChildResponse(ChildBase):
    """Schema for child response"""
    id: UUID
    user_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class DeviceTokenResponse(BaseModel):
    """Schema for device token generation response"""
    child_id: UUID
    device_token: str  # Plain text token (only returned once)
    token_created_at: datetime
    message: str = "Token generated successfully. Store this token securely, it will not be shown again."


class TokenValidationRequest(BaseModel):
    """Schema for validating a device token"""
    child_id: UUID
    device_token: str = Field(..., min_length=32, max_length=255)


class ChildBasicInfo(BaseModel):
    """Schema for basic child information (returned after token validation)"""
    id: UUID
    full_name: str
    birth_date: Optional[date] = None
    photo_url: Optional[str] = None
    device_token: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class TokenValidationResponse(BaseModel):
    """Schema for token validation response"""
    valid: bool
    child: Optional[ChildBasicInfo] = None
    message: str
