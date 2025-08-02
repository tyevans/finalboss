from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class UserRole(str, enum.Enum):
    """User roles within an organization"""
    OWNER = "owner"           # Full access, can delete organization
    ADMIN = "admin"           # Full access except deleting organization
    MEMBER = "member"         # Standard user access
    VIEWER = "viewer"         # Read-only access


class UserOrganization(Base):
    """
    Many-to-many relationship table between Users and Organizations.
    This allows users to belong to multiple organizations with different roles.
    """
    __tablename__ = "user_organizations"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    
    # Role and permissions
    role = Column(Enum(UserRole), default=UserRole.MEMBER, nullable=False)
    
    # Membership status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Optional invitation data
    invited_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    invitation_token = Column(String(255), nullable=True, unique=True)  # For pending invitations
    invitation_accepted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    organization = relationship("Organization")
    invited_by = relationship("User", foreign_keys=[invited_by_user_id])
    
    # Ensure unique user-organization pairs
    __table_args__ = (
        UniqueConstraint('user_id', 'organization_id', name='uq_user_organization'),
    )
    
    def __repr__(self):
        return f"<UserOrganization(user_id={self.user_id}, org_id={self.organization_id}, role={self.role})>"
    
    def to_dict(self):
        """Convert user-organization relationship to dictionary for API responses"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "organization_id": str(self.organization_id),
            "role": self.role.value,
            "is_active": self.is_active,
            "invitation_accepted_at": self.invitation_accepted_at.isoformat() if self.invitation_accepted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
