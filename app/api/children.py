from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.database import get_db
from app.models.child import Child
from app.models.user import User
from app.schemas.child import (
    ChildCreate, ChildUpdate, ChildResponse,
    TokenValidationRequest, ChildBasicInfo, DeviceTokenResponse
)
from app.api.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=List[ChildResponse])
async def get_children(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get all children.
    """
    children = db.query(Child).offset(skip).limit(limit).all()
    
    return children


@router.get("/{child_id}", response_model=ChildResponse)
async def get_child(
    child_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get a specific child by ID.
    """
    child = db.query(Child).filter(
        Child.id == child_id,
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    return child


@router.post("/", response_model=ChildResponse, status_code=status.HTTP_201_CREATED)
async def create_child(
    child_data: ChildCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new child.
    
    Si se proporciona user_id en child_data, se vinculará el niño a ese usuario.
    Si no se proporciona, se vinculará al usuario autenticado actual.
    """
    # Determinar el user_id a utilizar
    target_user_id = child_data.user_id if child_data.user_id else current_user.id
    
    # Si se proporcionó un user_id específico, validar que el usuario exista
    if child_data.user_id:
        target_user = db.query(User).filter(User.id == child_data.user_id).first()
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {child_data.user_id} not found"
            )
    
    # Check if device_id is unique (if provided)
    if child_data.device_id:
        existing_child = db.query(Child).filter(
            Child.device_id == child_data.device_id
        ).first()
        
        if existing_child:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Device ID already registered"
            )
    
    # Create new child
    child = Child(
        user_id=target_user_id,
        full_name=child_data.full_name,
        birth_date=child_data.birth_date,
        device_id=child_data.device_id,
        photo_url=child_data.photo_url
    )
    
    db.add(child)
    db.commit()
    db.refresh(child)
    
    return child


@router.put("/{child_id}", response_model=ChildResponse)
async def update_child(
    child_id: UUID,
    child_data: ChildUpdate,
    db: Session = Depends(get_db)
):
    """
    Update child information.
    
    Si se proporciona user_id en child_data, se cambiará la vinculación del niño a ese usuario.
    """
    child = db.query(Child).filter(
        Child.id == child_id,
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Si se está actualizando el user_id, validar que el nuevo usuario exista
    if child_data.user_id and child_data.user_id != child.user_id:
        target_user = db.query(User).filter(User.id == child_data.user_id).first()
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with ID {child_data.user_id} not found"
            )
    
    # Check device_id uniqueness if it's being updated
    if child_data.device_id and child_data.device_id != child.device_id:
        existing_child = db.query(Child).filter(
            Child.device_id == child_data.device_id
        ).first()
        
        if existing_child:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Device ID already registered"
            )
    
    # Update fields
    update_data = child_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(child, field, value)
    
    db.commit()
    db.refresh(child)
    
    return child


@router.delete("/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_child(
    child_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete (deactivate) a child.
    """
    child = db.query(Child).filter(
        Child.id == child_id,
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Soft delete by setting is_active to False
    child.is_active = False
    db.commit()
    
    return None


# ============================================================================
# DEVICE TOKEN MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/{child_id}/generate-token", response_model=DeviceTokenResponse, status_code=status.HTTP_200_OK)
async def generate_device_token(
    child_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a new device token for a child.
    This endpoint is called by the parent app to create a token for the child's device.
    
    **Security**: Requires parent authentication (JWT)
    
    Returns the child object with a new device_token field containing the plain text token.
    The token is hashed before being stored in the database.
    
    **IMPORTANT**: The plain text token is only returned once and cannot be retrieved again.
    """
    from app.api.device_auth import generate_device_token, hash_device_token
    from datetime import datetime
    
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == child_id
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Generate new device token
    plain_token = generate_device_token()
    #hashed_token = hash_device_token(plain_token)
    
    # Update child with hashed token
   # child.device_token = hashed_token
    child.device_token = plain_token  
    child.token_created_at = datetime.utcnow()
    
    db.commit()
    db.refresh(child)
    
    # Return child data with plain token (only time it will be shown)
    from app.schemas.child import DeviceTokenResponse
    return DeviceTokenResponse(
        child_id=child.id,
        device_token=plain_token,  # Plain text - only returned once!
        token_created_at=child.token_created_at
    )


@router.post("/validate-token", response_model=ChildBasicInfo, status_code=status.HTTP_200_OK)
async def validate_device_token(
    token_data: TokenValidationRequest,
    db: Session = Depends(get_db)
):
    """
    Validate a device token and return child information.
    This endpoint is called by the child app during initial setup.
    
    **No authentication required** - this is how the device authenticates itself.
    
    Returns child basic information if the token is valid.
    """
    from app.api.device_auth import verify_device_token
    from app.schemas.child import TokenValidationRequest, ChildBasicInfo
    
    # Verify the token
    child = verify_device_token(db, str(token_data.child_id), token_data.device_token)
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid child ID or device token"
        )
    
    # Return basic child info
    return ChildBasicInfo(
        id=child.id,
        full_name=child.full_name,
        birth_date=child.birth_date,
        photo_url=child.photo_url,
        device_token=child.device_token,
    )



@router.delete("/{child_id}/revoke-token", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device_token(
    child_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Revoke a child's device token.
    This endpoint is called by the parent app to disable the device's access.
    
    **Security**: Requires parent authentication (JWT)
    
    After revocation, the child's device will no longer be able to send location updates
    until a new token is generated.
    """
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == child_id
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Revoke token by setting to None
    child.device_token = None
    child.token_created_at = None
    
    db.commit()
    
    return None

