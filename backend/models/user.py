from sqlalchemy import Column, String, DateTime, Boolean, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid


class User(Base):
    """
    User model to map Keycloak users to our application data.
    This table stores additional user information not handled by Keycloak.
    """
    __tablename__ = "users"

    # Primary key - we'll use UUIDs for better security and distribution
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Keycloak user ID - this is the link between Keycloak and our system
    keycloak_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Basic user information (duplicated from Keycloak for easier queries)
    username = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    
    # Application-specific user data
    display_name = Column(String(255), nullable=True)  # Custom display name
    bio = Column(Text, nullable=True)  # User biography/description
    avatar_url = Column(String(500), nullable=True)  # Profile picture URL
    
    # User preferences and settings
    timezone = Column(String(50), nullable=True, default="UTC")
    language = Column(String(10), nullable=True, default="en")
    
    # Account status and metadata
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organizations = relationship("UserOrganization", foreign_keys="UserOrganization.user_id", back_populates="user")
    chat_sessions = relationship("AgentChatSession", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
    
    def to_dict(self):
        """Convert user to dictionary for API responses"""
        return {
            "id": str(self.id),
            "keycloak_id": self.keycloak_id,
            "username": self.username,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "display_name": self.display_name,
            "bio": self.bio,
            "avatar_url": self.avatar_url,
            "timezone": self.timezone,
            "language": self.language,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }
