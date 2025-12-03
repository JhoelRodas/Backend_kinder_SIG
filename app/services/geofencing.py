from sqlalchemy.orm import Session
from sqlalchemy import text
from uuid import UUID
from typing import Optional, Tuple
from app.models.child import Child
from app.models.monitoring_area import MonitoringArea, ChildAreaAssignment
from app.models.location import Location
from app.models.alert import Alert, AlertType, AlertStatus
from app.utils.spatial import extract_coordinates_from_point
from datetime import datetime, date


class GeofencingService:
    """
    Service for geofencing operations using PostGIS.
    Checks if a child's location is within their assigned monitoring area.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_active_assignment(self, child_id: UUID) -> Optional[ChildAreaAssignment]:
        """
        Get the active area assignment for a child.
        
        Args:
            child_id: UUID of the child
            
        Returns:
            Active ChildAreaAssignment or None
        """
        today = date.today()
        
        assignment = self.db.query(ChildAreaAssignment).filter(
            ChildAreaAssignment.child_id == child_id,
            ChildAreaAssignment.is_active == True,
            ChildAreaAssignment.start_date <= today,
            (ChildAreaAssignment.end_date.is_(None) | (ChildAreaAssignment.end_date >= today))
        ).first()
        
        return assignment
    
    def check_point_in_area(self, longitude: float, latitude: float, area_id: UUID) -> bool:
        """
        Check if a point is inside a monitoring area using PostGIS ST_Contains.
        
        Args:
            longitude: Point longitude
            latitude: Point latitude
            area_id: UUID of the monitoring area
            
        Returns:
            True if point is inside area, False otherwise
        """
        # Use PostGIS ST_Contains function for accurate spatial query
        query = text("""
            SELECT ST_Contains(
                geometry,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
            ) AS is_inside
            FROM monitoring_areas
            WHERE id = :area_id AND is_active = true
        """)
        
        result = self.db.execute(
            query,
            {"lon": longitude, "lat": latitude, "area_id": str(area_id)}
        ).first()
        
        if result:
            return result.is_inside
        
        return False
    
    def check_geofence(self, child_id: UUID, location: Location) -> Tuple[bool, Optional[Alert]]:
        """
        Main geofencing check. Determines if a child is inside their assigned area.
        Creates an alert if the child is outside the area.
        
        Args:
            child_id: UUID of the child
            location: Location object with GPS coordinates
            
        Returns:
            Tuple of (is_inside_area: bool, alert: Optional[Alert])
        """
        # Get child's active area assignment
        assignment = self.get_active_assignment(child_id)
        
        if not assignment:
            # No active assignment, can't perform geofencing
            return (True, None)  # Assume safe if no area assigned
        
        # Extract coordinates from location
        lon, lat = extract_coordinates_from_point(location.location)
        
        # Check if point is inside area using PostGIS
        is_inside = self.check_point_in_area(lon, lat, assignment.area_id)
        
        # Update location record with result
        location.is_inside_area = is_inside
        self.db.commit()
        
        # If outside area, check if we need to create an alert
        if not is_inside:
            alert = self._create_outside_area_alert(
                child_id=child_id,
                area_id=assignment.area_id,
                location_id=location.id
            )
            return (False, alert)
        
        return (True, None)
    
    def _create_outside_area_alert(
        self,
        child_id: UUID,
        area_id: UUID,
        location_id: UUID
    ) -> Optional[Alert]:
        """
        Create an alert for a child being outside their monitoring area.
        Only creates if there isn't already an active alert for this child.
        
        Args:
            child_id: UUID of the child
            area_id: UUID of the monitoring area
            location_id: UUID of the location that triggered the alert
            
        Returns:
            Created Alert or None if alert already exists
        """
        # Check if there's already an active alert for this child
        existing_alert = self.db.query(Alert).filter(
            Alert.child_id == child_id,
            Alert.alert_type == AlertType.OUTSIDE_AREA,
            Alert.status == AlertStatus.ACTIVE
        ).first()
        
        if existing_alert:
            # Don't create duplicate alerts
            return None
        
        # Get child and area details for the alert message
        child = self.db.query(Child).filter(Child.id == child_id).first()
        area = self.db.query(MonitoringArea).filter(MonitoringArea.id == area_id).first()
        
        if not child or not area:
            return None
        
        # Create new alert
        alert = Alert(
            child_id=child_id,
            area_id=area_id,
            location_id=location_id,
            alert_type=AlertType.OUTSIDE_AREA,
            status=AlertStatus.ACTIVE,
            title=f"⚠️ {child.full_name} salió del área",
            message=f"{child.full_name} ha salido del área de {area.name}. "
                   f"Por favor, verifica su ubicación inmediatamente.",
        )
        
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        
        return alert
    
    def get_area_bounds(self, area_id: UUID) -> Optional[dict]:
        """
        Get the bounding box of a monitoring area.
        Useful for centering maps.
        
        Args:
            area_id: UUID of the monitoring area
            
        Returns:
            Dict with min/max lat/lon or None
        """
        query = text("""
            SELECT 
                ST_XMin(geometry) as min_lon,
                ST_YMin(geometry) as min_lat,
                ST_XMax(geometry) as max_lon,
                ST_YMax(geometry) as max_lat
            FROM monitoring_areas
            WHERE id = :area_id
        """)
        
        result = self.db.execute(query, {"area_id": str(area_id)}).first()
        
        if result:
            return {
                "min_longitude": result.min_lon,
                "min_latitude": result.min_lat,
                "max_longitude": result.max_lon,
                "max_latitude": result.max_lat
            }
        
        return None
