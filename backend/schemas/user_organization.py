from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from uuid import UUID
from enum import Enum

from .user import UserResponse
from .organization import OrganizationResponse


class UserRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class UserOrganizationBase(BaseModel):
    role: UserRole = UserRole.MEMBER
    is_active: bool = True


class UserOrganizationCreate(UserOrganizationBase):
    user_id: UUID
    organization_id: UUID
    invited_by_user_id: Optional[UUID] = None


class UserOrganizationUpdate(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserOrganizationResponse(UserOrganizationBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    organization_id: UUID
    invited_by_user_id: Optional[UUID] = None
    invitation_accepted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class UserOrganizationWithDetails(UserOrganizationResponse):
    user: UserResponse | None = None
    organization: OrganizationResponse | None = None


class InviteUserRequest(BaseModel):
    email: str = Field(..., pattern=r'^[^@]+@[^@]+\.[^@]+$')
    role: UserRole = UserRole.MEMBER
