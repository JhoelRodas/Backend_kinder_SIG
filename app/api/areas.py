from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from geoalchemy2.shape import to_shape, from_shape
from shapely.geometry import Polygon, mapping
import json

from app.database import get_db
from app.models.monitoring_area import MonitoringArea
from app.models.user import User
from app.schemas.monitoring_area import (
    MonitoringAreaCreate,
    MonitoringAreaUpdate,
    MonitoringAreaResponse
)
from app.api.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=List[MonitoringAreaResponse])
async def get_areas(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all monitoring areas.
    """
    areas = db.query(MonitoringArea).filter(
        MonitoringArea.is_active == True
    ).offset(skip).limit(limit).all()
    
    # Convert geometry to GeoJSON for each area
    result = []
    for area in areas:
        area_dict = {
            "id": area.id,
            "name": area.name,
            "description": area.description,
            "address": area.address,
            "is_active": area.is_active,
            "created_at": area.created_at,
            "updated_at": area.updated_at,
            "geometry": None
        }
        
        if area.geometry:
            # Convert PostGIS geometry to GeoJSON
            shape = to_shape(area.geometry)
            area_dict["geometry"] = mapping(shape)
        
        result.append(MonitoringAreaResponse(**area_dict))
    
    return result


@router.get("/{area_id}", response_model=MonitoringAreaResponse)
async def get_area(
    area_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific monitoring area by ID.
    """
    area = db.query(MonitoringArea).filter(
        MonitoringArea.id == area_id
    ).first()
    
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring area not found"
        )
    
    # Convert geometry to GeoJSON
    area_dict = {
        "id": area.id,
        "name": area.name,
        "description": area.description,
        "address": area.address,
        "is_active": area.is_active,
        "created_at": area.created_at,
        "updated_at": area.updated_at,
        "geometry": None
    }
    
    if area.geometry:
        shape = to_shape(area.geometry)
        area_dict["geometry"] = mapping(shape)
    
    return MonitoringAreaResponse(**area_dict)


@router.post("/", response_model=MonitoringAreaResponse, status_code=status.HTTP_201_CREATED)
async def create_area(
    area_data: MonitoringAreaCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new monitoring area.
    """
    # Validate polygon coordinates (must have at least 3 points)
    if len(area_data.polygon_coordinates) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Polygon must have at least 3 coordinates"
        )
    
    # Ensure polygon is closed (first and last point are the same)
    coords = area_data.polygon_coordinates.copy()
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    
    # Create Shapely polygon from coordinates
    # Coordinates are [lng, lat] format
    polygon = Polygon(coords)
    
    # Create new monitoring area
    area = MonitoringArea(
        name=area_data.name,
        description=area_data.description,
        address=area_data.address,
        geometry=from_shape(polygon, srid=4326)
    )
    
    db.add(area)
    db.commit()
    db.refresh(area)
    
    # Prepare response
    area_dict = {
        "id": area.id,
        "name": area.name,
        "description": area.description,
        "address": area.address,
        "is_active": area.is_active,
        "created_at": area.created_at,
        "updated_at": area.updated_at,
        "geometry": mapping(to_shape(area.geometry))
    }
    
    return MonitoringAreaResponse(**area_dict)


@router.put("/{area_id}", response_model=MonitoringAreaResponse)
async def update_area(
    area_id: UUID,
    area_data: MonitoringAreaUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update monitoring area information.
    """
    area = db.query(MonitoringArea).filter(
        MonitoringArea.id == area_id
    ).first()
    
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring area not found"
        )
    
    # Update text fields
    if area_data.name is not None:
        area.name = area_data.name
    if area_data.description is not None:
        area.description = area_data.description
    if area_data.address is not None:
        area.address = area_data.address
    if area_data.is_active is not None:
        area.is_active = area_data.is_active
    
    # Update geometry if provided
    if area_data.polygon_coordinates is not None:
        if len(area_data.polygon_coordinates) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Polygon must have at least 3 coordinates"
            )
        
        coords = area_data.polygon_coordinates.copy()
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        
        polygon = Polygon(coords)
        area.geometry = from_shape(polygon, srid=4326)
    
    db.commit()
    db.refresh(area)
    
    # Prepare response
    area_dict = {
        "id": area.id,
        "name": area.name,
        "description": area.description,
        "address": area.address,
        "is_active": area.is_active,
        "created_at": area.created_at,
        "updated_at": area.updated_at,
        "geometry": mapping(to_shape(area.geometry))
    }
    
    return MonitoringAreaResponse(**area_dict)


@router.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_area(
    area_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete (deactivate) a monitoring area.
    """
    area = db.query(MonitoringArea).filter(
        MonitoringArea.id == area_id
    ).first()
    
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring area not found"
        )
    
    # Soft delete by setting is_active to False
    area.is_active = False
    db.commit()
    
    return None
