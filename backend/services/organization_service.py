from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from typing import List, Optional
from uuid import UUID
import logging
import re

from models.organization import Organization
from models.user_organization import UserOrganization, UserRole
from models.user import User
from schemas.organization import OrganizationCreate, OrganizationUpdate
from services.auth import CurrentUser

logger = logging.getLogger(__name__)


class OrganizationService:
    def __init__(self, db: Session):
        self.db = db

    def create_organization(
        self, 
        org_data: OrganizationCreate, 
        current_user: CurrentUser
    ) -> Organization:
        """Create a new organization and make the creator the owner"""
        
        # Generate slug from name if not provided or validate existing slug
        if not hasattr(org_data, 'slug') or not org_data.slug:
            org_data.slug = self._generate_slug(org_data.name)
        
        # Check if slug is unique
        existing_org = self.db.query(Organization).filter(
            Organization.slug == org_data.slug
        ).first()
        if existing_org:
            raise ValueError(f"Organization with slug '{org_data.slug}' already exists")
        
        # Create organization
        organization = Organization(**org_data.model_dump())
        self.db.add(organization)
        self.db.flush()  # Get the ID without committing
        
        # Make current user the owner
        membership = UserOrganization(
            user_id=current_user.db_user.id,
            organization_id=organization.id,
            role=UserRole.OWNER,
            is_active=True
        )
        self.db.add(membership)
        self.db.commit()
        
        self.db.refresh(organization)
        logger.info(f"Created organization '{organization.name}' with owner {current_user.username}")
        
        return organization

    def get_organization(self, org_id: UUID) -> Optional[Organization]:
        """Get organization by ID"""
        return self.db.query(Organization).filter(
            Organization.id == org_id,
            Organization.is_active == True
        ).first()

    def get_organization_by_slug(self, slug: str) -> Optional[Organization]:
        """Get organization by slug"""
        return self.db.query(Organization).filter(
            Organization.slug == slug,
            Organization.is_active == True
        ).first()

    def get_user_organizations(self, user_id: UUID) -> List[Organization]:
        """Get all organizations a user belongs to"""
        return self.db.query(Organization).join(UserOrganization).filter(
            and_(
                UserOrganization.user_id == user_id,
                UserOrganization.is_active == True,
                Organization.is_active == True
            )
        ).all()

    def update_organization(
        self, 
        org_id: UUID, 
        org_data: OrganizationUpdate,
        current_user: CurrentUser
    ) -> Optional[Organization]:
        """Update organization (requires admin or owner role)"""
        organization = self.get_organization(org_id)
        if not organization:
            return None
        
        # Update fields
        update_data = org_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(organization, field, value)
        
        self.db.commit()
        self.db.refresh(organization)
        
        logger.info(f"Updated organization '{organization.name}' by {current_user.username}")
        return organization

    def delete_organization(self, org_id: UUID, current_user: CurrentUser) -> bool:
        """Soft delete organization (requires owner role)"""
        organization = self.get_organization(org_id)
        if not organization:
            return False
        
        # Soft delete
        organization.is_active = False
        
        # Deactivate all memberships
        self.db.query(UserOrganization).filter(
            UserOrganization.organization_id == org_id
        ).update({"is_active": False})
        
        self.db.commit()
        
        logger.info(f"Deleted organization '{organization.name}' by {current_user.username}")
        return True

    def get_organization_members(self, org_id: UUID) -> List[UserOrganization]:
        """Get all active members of an organization with user data"""
        return self.db.query(UserOrganization).options(
            joinedload(UserOrganization.user)
        ).filter(
            and_(
                UserOrganization.organization_id == org_id,
                UserOrganization.is_active == True
            )
        ).all()

    def add_user_to_organization(
        self,
        org_id: UUID,
        user_id: UUID,
        role: UserRole,
        current_user: CurrentUser
    ) -> UserOrganization:
        """Add user to organization with specified role"""
        
        # Check if user already exists in organization
        existing_membership = self.db.query(UserOrganization).filter(
            and_(
                UserOrganization.user_id == user_id,
                UserOrganization.organization_id == org_id
            )
        ).first()
        
        if existing_membership:
            if existing_membership.is_active:
                raise ValueError("User is already a member of this organization")
            else:
                # Reactivate membership
                existing_membership.is_active = True
                existing_membership.role = role
                self.db.commit()
                return existing_membership
        
        # Create new membership
        membership = UserOrganization(
            user_id=user_id,
            organization_id=org_id,
            role=role,
            invited_by_user_id=current_user.db_user.id,
            is_active=True
        )
        self.db.add(membership)
        self.db.commit()
        self.db.refresh(membership)
        
        return membership

    def update_user_role(
        self,
        org_id: UUID,
        user_id: UUID,
        new_role: UserRole,
        current_user: CurrentUser
    ) -> Optional[UserOrganization]:
        """Update user role in organization"""
        
        membership = self.db.query(UserOrganization).filter(
            and_(
                UserOrganization.user_id == user_id,
                UserOrganization.organization_id == org_id,
                UserOrganization.is_active == True
            )
        ).first()
        
        if not membership:
            return None
        
        membership.role = new_role
        self.db.commit()
        self.db.refresh(membership)
        
        return membership

    def remove_user_from_organization(
        self,
        org_id: UUID,
        user_id: UUID,
        current_user: CurrentUser
    ) -> bool:
        """Remove user from organization"""
        
        membership = self.db.query(UserOrganization).filter(
            and_(
                UserOrganization.user_id == user_id,
                UserOrganization.organization_id == org_id,
                UserOrganization.is_active == True
            )
        ).first()
        
        if not membership:
            return False
        
        membership.is_active = False
        self.db.commit()
        
        return True

    def _generate_slug(self, name: str) -> str:
        """Generate URL-friendly slug from organization name"""
        # Convert to lowercase and replace spaces/special chars with hyphens
        slug = re.sub(r'[^\w\s-]', '', name.lower())
        slug = re.sub(r'[-\s]+', '-', slug).strip('-')
        
        # Ensure uniqueness
        base_slug = slug
        counter = 1
        while self.db.query(Organization).filter(Organization.slug == slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        return slug
