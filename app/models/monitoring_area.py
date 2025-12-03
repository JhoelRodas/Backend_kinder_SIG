from sqlalchemy import Column, String, Boolean, DateTime, Text, Date, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
import uuid
from app.database import Base


class MonitoringArea(Base):
    """
    Monitoring Area model representing kindergartens or safe zones.
    Uses PostGIS POLYGON geometry.
    """
    __tablename__ = "monitoring_areas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)  # e.g., "Kinder Santa Cruz"
    description = Column(Text)
    address = Column(String(500))
    
    # PostGIS geometry column - stores polygon in WGS84 (SRID 4326)
    geometry = Column(Geometry(geometry_type='POLYGON', srid=4326), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    
    # Relationships
    child_assignments = relationship("ChildAreaAssignment", back_populates="area", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="area")
    
    def __repr__(self):
        return f"<MonitoringArea(id={self.id}, name={self.name})>"


class ChildAreaAssignment(Base):
    """
    Assignment of a child to a monitoring area.
    Allows tracking which kindergarten a child should be at.
    """
    __tablename__ = "child_area_assignments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id = Column(UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    area_id = Column(UUID(as_uuid=True), ForeignKey("monitoring_areas.id", ondelete="CASCADE"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)  # NULL means assignment is ongoing
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    child = relationship("Child", back_populates="area_assignments")
    area = relationship("MonitoringArea", back_populates="child_assignments")
    
    # Ensure unique child-area combination
    __table_args__ = (
        UniqueConstraint('child_id', 'area_id', name='uq_child_area'),
    )
    
    def __repr__(self):
        return f"<ChildAreaAssignment(child_id={self.child_id}, area_id={self.area_id})>"
