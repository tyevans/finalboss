from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid


class Organization(Base):
    """
    Organization model for multi-tenant support.
    Users can belong to multiple organizations with different roles.
    """
    __tablename__ = "organizations"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization details
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Organization settings
    logo_url = Column(String(500), nullable=True)
    website_url = Column(String(500), nullable=True)
    
    # Billing and subscription info (for future use)
    subscription_tier = Column(String(50), default="free", nullable=False)
    max_users = Column(Integer, default=10, nullable=False)
    
    # Organization status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    members = relationship("UserOrganization", back_populates="organization")
    agents = relationship("Agent", back_populates="organization")
    inference_backends = relationship("InferenceBackend", back_populates="organization")
    projects = relationship("Project", back_populates="organization")
    workspaces = relationship("Workspace", back_populates="organization")
    
    def __repr__(self):
        return f"<Organization(id={self.id}, name='{self.name}', slug='{self.slug}')>"
    
    def to_dict(self):
        """Convert organization to dictionary for API responses"""
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "logo_url": self.logo_url,
            "website_url": self.website_url,
            "subscription_tier": self.subscription_tier,
            "max_users": self.max_users,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
