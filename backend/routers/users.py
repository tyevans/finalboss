from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_realm_roles
from services.user_service import UserService
from schemas.user import UserCreate, UserUpdate, UserResponse, UserWithOrganizations

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new user (admin only)"""
    # Check if user has admin role in Keycloak
    if "admin" not in current_user.realm_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required to create users"
        )
    
    try:
        user_service = UserService(db)
        user = user_service.create_user(user_data)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get current user information"""
    return current_user.db_user


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_data: UserUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user information"""
    user_service = UserService(db)
    user = user_service.update_user(current_user.db_user.id, user_data, current_user)
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return user


@router.get("/", response_model=List[UserResponse])
async def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None, min_length=1),
    organization_id: Optional[UUID] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get paginated list of users (admin only, or organization members if organization_id provided)"""
    
    user_service = UserService(db)
    
    if organization_id:
        # Check if user has access to the organization
        from services.auth import require_organization_access
        await require_organization_access(str(organization_id), current_user, db)
        
        # Search within organization
        if search:
            users = user_service.search_users(search, organization_id, skip, limit)
        else:
            users = user_service.search_users("", organization_id, skip, limit)
    else:
        # Global user search - requires admin role
        if "admin" not in current_user.realm_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin role required to list all users"
            )
        
        if search:
            users = user_service.search_users(search, None, skip, limit)
        else:
            users = user_service.get_users(skip, limit)
    
    return users


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user by ID (admin only, or self)"""
    
    # Users can view their own profile, admins can view any profile
    if user_id != current_user.db_user.id and "admin" not in current_user.realm_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view user"
        )
    
    user_service = UserService(db)
    user = user_service.get_user(user_id)
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return user


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user (admin only, or self)"""
    
    # Users can update their own profile, admins can update any profile
    if user_id != current_user.db_user.id and "admin" not in current_user.realm_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to update user"
        )
    
    user_service = UserService(db)
    user = user_service.update_user(user_id, user_data, current_user)
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete user (admin only, or self)"""
    
    # Users can delete their own account, admins can delete any account
    if user_id != current_user.db_user.id and "admin" not in current_user.realm_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to delete user"
        )
    
    user_service = UserService(db)
    success = user_service.delete_user(user_id, current_user)
    
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get("/{user_id}/organizations", response_model=List[dict])
async def get_user_organizations(
    user_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's organization memberships (admin only, or self)"""
    
    # Users can view their own organizations, admins can view any user's organizations
    if user_id != current_user.db_user.id and "admin" not in current_user.realm_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view user organizations"
        )
    
    user_service = UserService(db)
    memberships = user_service.get_user_organizations(user_id)
    
    # Return organization details with membership info
    result = []
    for membership in memberships:
        org_data = membership.organization.to_dict()
        org_data["membership"] = membership.to_dict()
        result.append(org_data)
    
    return result


@router.post("/search", response_model=List[UserResponse])
async def search_users(
    search: str = Query(..., min_length=1),
    organization_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search users by name, email, or username"""
    
    user_service = UserService(db)
    
    if organization_id:
        # Check if user has access to the organization
        from services.auth import require_organization_access
        await require_organization_access(str(organization_id), current_user, db)
        
        # Search within organization
        users = user_service.search_users(search, organization_id, skip, limit)
    else:
        # Global search - requires admin role
        if "admin" not in current_user.realm_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin role required for global user search"
            )
        
        users = user_service.search_users(search, None, skip, limit)
    
    return users
