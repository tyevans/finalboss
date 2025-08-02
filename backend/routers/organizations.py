from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_admin, require_organization_owner, require_organization_access, can_manage_user_in_organization
from services.organization_service import OrganizationService
from services.user_service import UserService
from schemas.organization import OrganizationCreate, OrganizationUpdate, OrganizationResponse, OrganizationWithMembers
from schemas.user_organization import UserOrganizationResponse, UserOrganizationUpdate, InviteUserRequest, UserRole as SchemaUserRole, UserOrganizationWithDetails
from models.user_organization import UserRole as ModelUserRole

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


@router.post("/", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_data: OrganizationCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new organization"""
    try:
        org_service = OrganizationService(db)
        organization = org_service.create_organization(org_data, current_user)
        return organization
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=List[OrganizationResponse])
async def get_my_organizations(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all organizations the current user belongs to"""
    org_service = OrganizationService(db)
    organizations = org_service.get_user_organizations(current_user.db_user.id)
    return organizations


@router.get("/{organization_id}", response_model=OrganizationResponse)
async def get_organization(
    organization_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get organization details (requires membership)"""
    # Check access
    await require_organization_access(str(organization_id), current_user, db)
    
    org_service = OrganizationService(db)
    organization = org_service.get_organization(organization_id)
    
    if not organization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    
    return organization


@router.put("/{organization_id}", response_model=OrganizationResponse)
async def update_organization(
    organization_id: UUID,
    org_data: OrganizationUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update organization (requires admin or owner role)"""
    # Check admin access
    await require_organization_admin(str(organization_id), current_user, db)
    
    org_service = OrganizationService(db)
    organization = org_service.update_organization(organization_id, org_data, current_user)
    
    if not organization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    
    return organization


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(
    organization_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete organization (requires owner role)"""
    # Check owner access
    await require_organization_owner(str(organization_id), current_user, db)
    
    org_service = OrganizationService(db)
    success = org_service.delete_organization(organization_id, current_user)
    
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")


@router.get("/{organization_id}/members", response_model=List[UserOrganizationWithDetails])
async def get_organization_members(
    organization_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all members of an organization (requires membership)"""
    # Check access
    await require_organization_access(str(organization_id), current_user, db)
    
    org_service = OrganizationService(db)
    members = org_service.get_organization_members(organization_id)
    return members


@router.post("/{organization_id}/members/{user_id}", response_model=UserOrganizationResponse, status_code=status.HTTP_201_CREATED)
async def add_user_to_organization(
    organization_id: UUID,
    user_id: UUID,
    role: SchemaUserRole,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add user to organization with specified role (requires admin or owner)"""
    # Check admin access
    manager_membership = await require_organization_admin(str(organization_id), current_user, db)
    
    # Check if current user can assign this role
    if not can_manage_user_in_organization(manager_membership.role, ModelUserRole(role.value)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot assign role '{role.value}' with your current permissions"
        )
    
    try:
        org_service = OrganizationService(db)
        membership = org_service.add_user_to_organization(
            organization_id, 
            user_id, 
            ModelUserRole(role.value), 
            current_user
        )
        return membership
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/{organization_id}/members/{user_id}", response_model=UserOrganizationResponse)
async def update_user_role(
    organization_id: UUID,
    user_id: UUID,
    role_data: UserOrganizationUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user role in organization (requires admin or owner)"""
    # Check admin access
    manager_membership = await require_organization_admin(str(organization_id), current_user, db)
    
    # Check if current user can assign this role
    if role_data.role and not can_manage_user_in_organization(manager_membership.role, ModelUserRole(role_data.role.value)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot assign role '{role_data.role.value}' with your current permissions"
        )
    
    org_service = OrganizationService(db)
    
    if role_data.role:
        membership = org_service.update_user_role(
            organization_id, 
            user_id, 
            ModelUserRole(role_data.role.value), 
            current_user
        )
    else:
        # Handle other updates if needed
        membership = None
    
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User membership not found")
    
    return membership


@router.delete("/{organization_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_user_from_organization(
    organization_id: UUID,
    user_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove user from organization (requires admin or owner, or self-removal)"""
    
    # Users can remove themselves, or admins/owners can remove others
    if user_id != current_user.db_user.id:
        manager_membership = await require_organization_admin(str(organization_id), current_user, db)
        
        # Get target user's membership to check if manager can remove them
        org_service = OrganizationService(db)
        target_membership = None
        members = org_service.get_organization_members(organization_id)
        
        for member in members:
            if member.user_id == user_id:
                target_membership = member
                break
        
        if target_membership and not can_manage_user_in_organization(manager_membership.role, target_membership.role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot remove user with higher or equal privileges"
            )
    else:
        # User removing themselves - just check they have access
        await require_organization_access(str(organization_id), current_user, db)
        org_service = OrganizationService(db)
    
    success = org_service.remove_user_from_organization(organization_id, user_id, current_user)
    
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User membership not found")


@router.post("/{organization_id}/invite", response_model=dict)
async def invite_user_to_organization(
    organization_id: UUID,
    invite_data: InviteUserRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Invite user to organization via email (requires admin or owner)"""
    # Check admin access
    manager_membership = await require_organization_admin(str(organization_id), current_user, db)
    
    # Check if current user can assign this role
    if not can_manage_user_in_organization(manager_membership.role, ModelUserRole(invite_data.role.value)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot invite user with role '{invite_data.role.value}' with your current permissions"
        )
    
    # Check if user already exists
    user_service = UserService(db)
    existing_user = user_service.get_user_by_email(invite_data.email)
    
    if existing_user:
        # Add existing user directly
        try:
            org_service = OrganizationService(db)
            membership = org_service.add_user_to_organization(
                organization_id,
                existing_user.id,
                ModelUserRole(invite_data.role.value),
                current_user
            )
            return {
                "message": "User added to organization",
                "user_exists": True,
                "membership_id": str(membership.id)
            }
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    else:
        # TODO: Implement email invitation flow
        # For now, return a message indicating the invitation would be sent
        return {
            "message": f"Invitation would be sent to {invite_data.email}",
            "user_exists": False,
            "role": invite_data.role.value
        }
