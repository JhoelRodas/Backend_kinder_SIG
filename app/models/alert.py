from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.database import Base


class AlertType(str, enum.Enum):
    """Alert types enumeration"""
    OUTSIDE_AREA = "OUTSIDE_AREA"
    LOW_BATTERY = "LOW_BATTERY"
    DEVICE_OFFLINE = "DEVICE_OFFLINE"
    MANUAL = "MANUAL"


class AlertStatus(str, enum.Enum):
    """Alert status enumeration"""
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class Alert(Base):
    """
    Alert model representing notifications sent to parents/guardians.
    """
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    child_id = Column(UUID(as_uuid=True), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    area_id = Column(UUID(as_uuid=True), ForeignKey("monitoring_areas.id"))
    location_id = Column(UUID(as_uuid=True), ForeignKey("locations.id"))
    
    alert_type = Column(SQLEnum(AlertType), nullable=False)
    status = Column(SQLEnum(AlertStatus), default=AlertStatus.ACTIVE, index=True)
    
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    acknowledged_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    
    # Relationships
    child = relationship("Child", back_populates="alerts")
    area = relationship("MonitoringArea", back_populates="alerts")
    location = relationship("Location", back_populates="alerts")
    
    def __repr__(self):
        return f"<Alert(id={self.id}, type={self.alert_type}, status={self.status})>"
