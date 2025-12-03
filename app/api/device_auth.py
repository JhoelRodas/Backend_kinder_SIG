"""
Device Authentication Module for Child Tracking App

This module provides device token authentication as an alternative to JWT authentication.
Device tokens are used by the child's smartphone to send location updates without
requiring the parent's login credentials.
"""
from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.orm import Session
from typing import Optional, Union
import secrets
from datetime import datetime

from app.database import get_db
from app.models.child import Child
from app.models.user import User
from app.utils.security import hash_password, verify_password
from app.api.auth import get_current_user


def generate_device_token() -> str:
    """
    Generate a cryptographically secure random device token.
    Returns a 64-character hexadecimal string.
    """
    return secrets.token_hex(32)  # 32 bytes = 64 hex characters


def hash_device_token(token: str) -> str:
    """
    Hash a device token using the same security as passwords.
    """
    return hash_password(token)


def verify_device_token(db: Session, child_id: str, device_token: str) -> Optional[Child]:
    """
    Verify a device token matches the stored hash for a child.
    
    Args:
        db: Database session
        child_id: UUID of the child
        device_token: Plain text device token to verify
    
    Returns:
        Child object if valid, None otherwise
    """
    child = db.query(Child).filter(
        Child.id == child_id,
        Child.is_active == True
    ).first()
    
    if not child or not child.device_token:
        return None
    
    # Verify the token hash
    #Quita la verificacion de la contraseña
    #if verify_password(device_token, child.device_token):
     #   return child

    if device_token == child.device_token:
        return child    
    
    return None


async def get_child_from_device_token(
    x_device_token: str = Header(None, description="Device token for authentication"),
    db: Session = Depends(get_db)
) -> Child:
    """
    FastAPI dependency to authenticate a child device using a device token.
    Extracts the device token from the X-Device-Token header.
    
    Raises:
        HTTPException: 401 if token is missing or invalid
    
    Returns:
        Child object if authentication successful
    """
    if not x_device_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device token required. Please include X-Device-Token header.",
            headers={"WWW-Authenticate": "DeviceToken"},
        )
    
    # Try to find child by matching token hash
    # We need to check all children with tokens (inefficient but necessary for hashing)
    children = db.query(Child).filter(
        Child.device_token.isnot(None),
        Child.is_active == True
    ).all()
    
    for child in children:
        #if verify_password(x_device_token, child.device_token):
         #   return child
         if x_device_token == child.device_token:
             return child
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or revoked device token",
        headers={"WWW-Authenticate": "DeviceToken"},
    )


async def get_child_from_token_or_user(
    x_device_token: Optional[str] = Header(None, description="Device token for child app"),
    authorization: Optional[str] = Header(None, description="JWT Bearer token for parent app"),
    db: Session = Depends(get_db)
) -> tuple[Child, Optional[User]]:
    """
    Hybrid dependency that accepts either device token OR JWT authentication.
    This is used for location endpoints that can be called by both apps.
    
    Priority:
    1. If X-Device-Token is present, authenticate as device
    2. If Authorization is present, authenticate as parent user
    
    Returns:
        Tuple of (Child, User|None) - User is None if authenticated via device token
    
    Raises:
        HTTPException: 401 if neither authentication method succeeds
    """
    # Try device token first
    if x_device_token:
        child = await get_child_from_device_token(x_device_token, db)
        return (child, None)
    
    # Try JWT authentication
    if authorization and authorization.startswith("Bearer "):
        from app.api.auth import oauth2_scheme, get_current_user
        token = authorization.split(" ")[1]
        
        # Get the current user from JWT
        user = await get_current_user(token, db)
        
        # For now, we don't know which child - this will need child_id from request body
        # This is mainly for parent app which will specify child_id
        return (None, user)
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Provide either X-Device-Token or Authorization header.",
        headers={"WWW-Authenticate": "DeviceToken, Bearer"},
    )
