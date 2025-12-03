from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from app.database import get_db
from app.models.alert import Alert, AlertStatus
from app.models.child import Child
from app.models.monitoring_area import MonitoringArea
from app.models.location import Location
from app.models.user import User
from app.schemas.alert import AlertCreate, AlertUpdate, AlertResponse, AlertWithDetails
from app.api.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=List[AlertResponse])
async def get_alerts(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[AlertStatus] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all alerts for the current user's children.
    Can be filtered by status.
    """
    # Get all child IDs for current user
    child_ids = db.query(Child.id).filter(Child.user_id == current_user.id).all()
    child_ids = [child_id[0] for child_id in child_ids]
    
    # Build query
    query = db.query(Alert).filter(Alert.child_id.in_(child_ids))
    
    # Apply status filter if provided
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    
    # Order by most recent first
    alerts = query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
    
    return alerts


@router.get("/with-details", response_model=List[AlertWithDetails])
async def get_alerts_with_details(
    skip: int = 0,
    limit: int = 10,
    status_filter: Optional[AlertStatus] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get alerts with full details (child name, area name, location).
    """
    # Get all child IDs for current user
    child_ids = db.query(Child.id).filter(Child.user_id == current_user.id).all()
    child_ids = [child_id[0] for child_id in child_ids]
    
    # Build query with joins
    query = db.query(
        Alert,
        Child.full_name.label('child_name'),
        MonitoringArea.name.label('area_name'),
        Location.latitude.label('location_latitude'),
        Location.longitude.label('location_longitude')
    ).join(
        Child, Alert.child_id == Child.id
    ).outerjoin(
        MonitoringArea, Alert.area_id == MonitoringArea.id
    ).outerjoin(
        Location, Alert.location_id == Location.id
    ).filter(
        Alert.child_id.in_(child_ids)
    )
    
    # Apply status filter if provided
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    
    # Order by most recent first
    results = query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
    
    # Transform results
    alerts_with_details = []
    for alert, child_name, area_name, location_lat, location_lng in results:
        alert_dict = {
            "id": alert.id,
            "child_id": alert.child_id,
            "area_id": alert.area_id,
            "location_id": alert.location_id,
            "alert_type": alert.alert_type,
            "status": alert.status,
            "title": alert.title,
            "message": alert.message,
            "created_at": alert.created_at,
            "acknowledged_at": alert.acknowledged_at,
            "resolved_at": alert.resolved_at,
            "child_name": child_name,
            "area_name": area_name,
            "location_latitude": location_lat,
            "location_longitude": location_lng
        }
        alerts_with_details.append(AlertWithDetails(**alert_dict))
    
    return alerts_with_details


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific alert by ID.
    """
    # Get all child IDs for current user
    child_ids = db.query(Child.id).filter(Child.user_id == current_user.id).all()
    child_ids = [child_id[0] for child_id in child_ids]
    
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.child_id.in_(child_ids)
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    return alert


@router.post("/", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert_data: AlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new alert.
    """
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == alert_data.child_id,
        Child.user_id == current_user.id
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Create new alert
    alert = Alert(
        child_id=alert_data.child_id,
        area_id=alert_data.area_id,
        location_id=alert_data.location_id,
        alert_type=alert_data.alert_type,
        title=alert_data.title,
        message=alert_data.message,
        status=AlertStatus.ACTIVE
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    return alert


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert_status(
    alert_id: UUID,
    alert_data: AlertUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update alert status (acknowledge or resolve).
    """
    # Get all child IDs for current user
    child_ids = db.query(Child.id).filter(Child.user_id == current_user.id).all()
    child_ids = [child_id[0] for child_id in child_ids]
    
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.child_id.in_(child_ids)
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    # Update status
    if alert_data.status:
        alert.status = alert_data.status
        
        # Set timestamps based on status
        if alert_data.status == AlertStatus.ACKNOWLEDGED and not alert.acknowledged_at:
            alert.acknowledged_at = datetime.utcnow()
        elif alert_data.status == AlertStatus.RESOLVED and not alert.resolved_at:
            alert.resolved_at = datetime.utcnow()
    
    db.commit()
    db.refresh(alert)
    
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete an alert permanently.
    """
    # Get all child IDs for current user
    child_ids = db.query(Child.id).filter(Child.user_id == current_user.id).all()
    child_ids = [child_id[0] for child_id in child_ids]
    
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.child_id.in_(child_ids)
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    db.delete(alert)
    db.commit()
    
    return None
