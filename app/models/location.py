from sqlalchemy import Column, Float, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
import uuid
from app.database import Base


class Location(Base):
    """
    Location model storing GPS coordinates history of children.
    Uses PostGIS POINT geometry.
    """
    __tablename__ = "locations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id = Column(UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    
    # PostGIS geometry column - stores point in WGS84 (SRID 4326)
    location = Column(Geometry(geometry_type='POINT', srid=4326), nullable=False)
    
    accuracy = Column(Float)  # GPS accuracy in meters
    timestamp = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    battery_level = Column(Integer)  # Battery percentage (0-100)
    
    # Cached geofencing result for quick querying
    is_inside_area = Column(Boolean)
    
    # Relationships
    child = relationship("Child", back_populates="locations")
    alerts = relationship("Alert", back_populates="location")
    
    def __repr__(self):
        return f"<Location(id={self.id}, child_id={self.child_id}, timestamp={self.timestamp})>"
    
    @property
    def latitude(self):
        """Extract latitude from geometry (requires database query or shapely)"""
        # This would need to be populated when fetching from DB
        return None
    
    @property
    def longitude(self):
        """Extract longitude from geometry (requires database query or shapely)"""
        # This would need to be populated when fetching from DB
        return None
