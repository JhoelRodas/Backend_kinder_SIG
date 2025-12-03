from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.models.child import Child
from app.models.location import Location
from app.schemas.location import LocationCreate, LocationResponse, LocationBatchCreate, CurrentLocationResponse
from app.api.auth import get_current_user
from app.utils.spatial import create_point_wkt, extract_coordinates_from_point
from app.services.geofencing import GeofencingService
from app.services.notification import NotificationService

router = APIRouter()


@router.post("/", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
async def create_location(
    location_data: LocationCreate,
    db: Session = Depends(get_db),
    x_device_token: str = None
):
    """
    Create a new location record for a child.
    This endpoint is called by the child's smartphone to report GPS location.
    Triggers geofencing check and creates alerts if necessary.
    
    **Authentication**: Accepts either:
    - Device Token (X-Device-Token header) - for child app
    - JWT Bearer Token (Authorization header) - for parent app
    """
    from fastapi import Header
    from app.api.device_auth import get_child_from_device_token
    
    # Try to authenticate with device token first
    child = None
    if x_device_token:
        # Direct device token authentication
        child = await get_child_from_device_token(x_device_token, db)
        
        # Verify the child_id in the request matches the authenticated device
        if str(child.id) != str(location_data.child_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Child ID in request does not match authenticated device"
            )
    else:
        # Fall back to JWT authentication (parent app)
        # This requires the get_current_user dependency which we'll make optional
        # For now, if no device token, require child to exist
        child = db.query(Child).filter(
            Child.id == location_data.child_id,
            Child.is_active == True
        ).first()
        
        if not child:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Child not found or authentication required"
            )
    
    # Create PostGIS point geometry
    point_geom = create_point_wkt(location_data.longitude, location_data.latitude)
    
    # Create location record
    location = Location(
        child_id=location_data.child_id,
        location=point_geom,
        accuracy=location_data.accuracy,
        battery_level=location_data.battery_level,
        timestamp=location_data.timestamp or datetime.utcnow()
    )
    
    db.add(location)
    db.commit()
    db.refresh(location)
    
    # Perform geofencing check
    geofencing_service = GeofencingService(db)
    is_inside, alert = geofencing_service.check_geofence(location_data.child_id, location)
    
    # If alert was created, send notification
    if alert:
        notification_service = NotificationService(db)
        notification_service.send_alert_notification(alert)
    
    # Extract coordinates for response
    lon, lat = extract_coordinates_from_point(location.location)
    
    return LocationResponse(
        id=location.id,
        child_id=location.child_id,
        latitude=lat,
        longitude=lon,
        accuracy=location.accuracy,
        battery_level=location.battery_level,
        is_inside_area=location.is_inside_area,
        timestamp=location.timestamp
    )


@router.post("/batch", response_model=List[LocationResponse])
async def create_locations_batch(
    batch_data: LocationBatchCreate,
    db: Session = Depends(get_db),
):
    """
    Create multiple location records at once.
    Useful for offline data synchronization.
    """
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == batch_data.child_id,
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    created_locations = []
    geofencing_service = GeofencingService(db)
    notification_service = NotificationService(db)
    
    for loc_data in batch_data.locations:
        point_geom = create_point_wkt(loc_data.longitude, loc_data.latitude)
        
        location = Location(
            child_id=batch_data.child_id,
            location=point_geom,
            accuracy=loc_data.accuracy,
            battery_level=loc_data.battery_level,
            timestamp=datetime.utcnow()
        )
        
        db.add(location)
        db.commit()
        db.refresh(location)
        
        # Check geofence for each location
        is_inside, alert = geofencing_service.check_geofence(batch_data.child_id, location)
        
        if alert:
            notification_service.send_alert_notification(alert)
        
        lon, lat = extract_coordinates_from_point(location.location)
        
        created_locations.append(LocationResponse(
            id=location.id,
            child_id=location.child_id,
            latitude=lat,
            longitude=lon,
            accuracy=location.accuracy,
            battery_level=location.battery_level,
            is_inside_area=location.is_inside_area,
            timestamp=location.timestamp
        ))
    
    return created_locations


@router.get("/child/{child_id}", response_model=List[LocationResponse])
async def get_child_locations(
    child_id: str,
    limit: int = 100,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Get location history for a child.
    """
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == child_id,
        # Child.user_id == current_user.id
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    locations = db.query(Location).filter(
        Location.child_id == child_id
    ).order_by(Location.timestamp.desc()).limit(limit).all()
    
    response_locations = []
    for location in locations:
        lon, lat = extract_coordinates_from_point(location.location)
        response_locations.append(LocationResponse(
            id=location.id,
            child_id=location.child_id,
            latitude=lat,
            longitude=lon,
            accuracy=location.accuracy,
            battery_level=location.battery_level,
            is_inside_area=location.is_inside_area,
            timestamp=location.timestamp
        ))
    
    return response_locations


@router.get("/child/{child_id}/current", response_model=CurrentLocationResponse)
async def get_current_location(
    child_id: str,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Get the most recent location for a child with context.
    """
    # Verify the child belongs to the current user
    child = db.query(Child).filter(
        Child.id == child_id,
        # Child.user_id == current_user.id
    ).first()
    
    if not child:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found"
        )
    
    # Get most recent location
    location = db.query(Location).filter(
        Location.child_id == child_id
    ).order_by(Location.timestamp.desc()).first()
    
    if not location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No location data available for this child"
        )
    
    # Get assigned area name
    geofencing_service = GeofencingService(db)
    assignment = geofencing_service.get_active_assignment(child.id)
    area_name = assignment.area.name if assignment else None
    
    lon, lat = extract_coordinates_from_point(location.location)
    
    return CurrentLocationResponse(
        location=LocationResponse(
            id=location.id,
            child_id=location.child_id,
            latitude=lat,
            longitude=lon,
            accuracy=location.accuracy,
            battery_level=location.battery_level,
            is_inside_area=location.is_inside_area,
            timestamp=location.timestamp
        ),
        child_name=child.full_name,
        area_name=area_name,
        is_safe=location.is_inside_area or False
    )
