from sqlalchemy import Column, String, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.database import Base


class Child(Base):
    """
    Child model representing the children being monitored.
    """
    __tablename__ = "children"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    full_name = Column(String(255), nullable=False)
    birth_date = Column(Date)
    device_id = Column(String(255), unique=True, index=True)  # Smartphone ID or IMEI
    photo_url = Column(String(6000))
    device_token = Column(String(255), unique=True, index=True)  # Hashed device token for authentication
    token_created_at = Column(DateTime(timezone=True))  # When the token was generated
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    
    # Relationships
    user = relationship("User", back_populates="children")
    locations = relationship("Location", back_populates="child", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="child", cascade="all, delete-orphan")
    area_assignments = relationship("ChildAreaAssignment", back_populates="child", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Child(id={self.id}, name={self.full_name}, device_id={self.device_id})>"
