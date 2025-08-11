from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from keycloak import KeycloakOpenID
from sqlalchemy.orm import Session
from typing import List, Optional
from functools import wraps
import logging
from jose import jwt

from config import settings
from database import get_db
from models.user import User
from models.organization import Organization
from models.user_organization import UserOrganization, UserRole

logger = logging.getLogger(__name__)

# Keycloak configuration
keycloak_openid = KeycloakOpenID(
    server_url=settings.keycloak_url,
    client_id=settings.keycloak_client_id,
    realm_name=settings.keycloak_realm,
    verify=True
)

security = HTTPBearer()


class CurrentUser:
    """Class to hold current user information"""
    def __init__(self, keycloak_user: dict, db_user: User):
        self.keycloak_user = keycloak_user
        self.db_user = db_user  # This will never be None after get_current_user
        self.keycloak_id = keycloak_user.get("sub")
        self.username = keycloak_user.get("preferred_username")
        self.email = keycloak_user.get("email")
        self.first_name = keycloak_user.get("given_name")
        self.last_name = keycloak_user.get("family_name")
        
        # Extract roles from multiple possible locations
        realm_roles = []
        client_roles = []
        
        # Check realm_access for realm roles
        if "realm_access" in keycloak_user and "roles" in keycloak_user["realm_access"]:
            realm_roles = keycloak_user["realm_access"]["roles"]
        
        # Check resource_access for client roles
        if "resource_access" in keycloak_user:
            for client_id, client_data in keycloak_user["resource_access"].items():
                if "roles" in client_data:
                    client_roles.extend(client_data["roles"])
        
        # Also check if roles are directly in the token (some configurations)
        if "roles" in keycloak_user:
            realm_roles.extend(keycloak_user["roles"])
        
        # Combine all roles and remove duplicates
        all_roles = list(set(realm_roles + client_roles))
        
        self.realm_roles = realm_roles
        self.client_roles = client_roles
        self.all_roles = all_roles
        
        logger.debug(f"User {self.username} roles - Realm: {realm_roles}, Client: {client_roles}, All: {all_roles}")
    
    @property
    def id(self):
        """Get the database user ID"""
        return self.db_user.id if self.db_user else None


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify JWT token with Keycloak"""
    token = credentials.credentials
    
    try:
        # First verify the token is valid with userinfo
        userinfo = keycloak_openid.userinfo(token)
        
        # Decode the JWT token directly to get all claims including roles
        # Note: This doesn't verify the signature again (userinfo already did that)
        import jwt
        decoded_token = jwt.decode(token, options={"verify_signature": False})
        
        # Merge userinfo with decoded token data, prioritizing decoded token for roles
        combined_info = {**userinfo, **decoded_token}
        
        logger.info(f"Token validated successfully for user: {userinfo.get('preferred_username', 'unknown')}")
        logger.debug(f"Decoded token claims: {list(decoded_token.keys())}")
        
        return combined_info
        
    except Exception as e:
        logger.error(f"Token verification failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    token_info: dict = Depends(verify_token),
    db: Session = Depends(get_db)
) -> CurrentUser:
    """Get current user from token and optionally sync with database"""
    keycloak_id = token_info.get("sub")
    
    if not keycloak_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing subject"
        )
    
    # Try to find user in our database
    db_user = db.query(User).filter(User.keycloak_id == keycloak_id).first()
    
    # Create user if doesn't exist
    if not db_user:
        username = token_info.get("preferred_username")
        email = token_info.get("email")
        
        if not username or not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid token: missing required user information"
            )
        
        db_user = User(
            keycloak_id=keycloak_id,
            username=username,
            email=email,
            first_name=token_info.get("given_name"),
            last_name=token_info.get("family_name"),
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        logger.info(f"Created new user in database: {db_user.username}")
    
    return CurrentUser(keycloak_user=token_info, db_user=db_user)


def require_realm_roles(required_roles: List[str]):
    """Decorator to require specific Keycloak roles (checks both realm and client roles)"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = None
            for arg in args:
                if isinstance(arg, CurrentUser):
                    current_user = arg
                    break
            
            if not current_user:
                # Look in kwargs
                current_user = kwargs.get('current_user')
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Current user not found in function arguments"
                )
            
            # Check all available roles (realm + client roles)
            user_roles = current_user.all_roles
            logger.debug(f"Role check - Required: {required_roles}, User has: {user_roles}")
            
            if not any(role in user_roles for role in required_roles):
                logger.warning(f"Access denied for user {current_user.username}. Required: {required_roles}, Has: {user_roles}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required roles: {required_roles}. User has roles: {user_roles}"
                )
            
            logger.info(f"Access granted for user {current_user.username} with roles: {user_roles}")
            return await func(*args, **kwargs)
        return wrapper
    return decorator


async def require_organization_role(
    organization_id: str,
    required_roles: List[UserRole],
    current_user: CurrentUser,
    db: Session
) -> UserOrganization:
    """Check if user has required role in organization"""
    logger.debug(f"Checking organization role for user {current_user.username} (ID: {current_user.db_user.id}) in organization {organization_id}")
    logger.debug(f"Required roles: {[role.value for role in required_roles]}")
    
    # Check if user is a member of the organization with required role
    membership = db.query(UserOrganization).filter(
        UserOrganization.user_id == current_user.db_user.id,
        UserOrganization.organization_id == organization_id,
        UserOrganization.is_active == True,
        UserOrganization.role.in_(required_roles)
    ).first()
    
    if not membership:
        # Check if user has any membership at all (for better debugging)
        any_membership = db.query(UserOrganization).filter(
            UserOrganization.user_id == current_user.db_user.id,
            UserOrganization.organization_id == organization_id
        ).first()
        
        if any_membership:
            logger.warning(f"User {current_user.username} has membership in org {organization_id} but wrong role/inactive. Role: {any_membership.role}, Active: {any_membership.is_active}")
        else:
            logger.warning(f"User {current_user.username} has no membership in organization {organization_id}")
            
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions in organization. Required roles: {[role.value for role in required_roles]}"
        )
    
    logger.debug(f"User {current_user.username} has role {membership.role} in organization {organization_id}")
    return membership


async def require_organization_access(
    organization_id: str,
    current_user: CurrentUser,
    db: Session
) -> UserOrganization:
    """Check if user has any access to organization"""
    logger.debug(f"Checking organization access for user {current_user.username} to organization {organization_id}")
    return await require_organization_role(
        organization_id,
        [UserRole.OWNER, UserRole.ADMIN, UserRole.MEMBER, UserRole.VIEWER],
        current_user,
        db
    )


async def require_organization_admin(
    organization_id: str,
    current_user: CurrentUser,
    db: Session
) -> UserOrganization:
    """Check if user has admin or owner role in organization"""
    return await require_organization_role(
        organization_id,
        [UserRole.OWNER, UserRole.ADMIN],
        current_user,
        db
    )


async def require_organization_owner(
    organization_id: str,
    current_user: CurrentUser,
    db: Session
) -> UserOrganization:
    """Check if user is owner of organization"""
    return await require_organization_role(
        organization_id,
        [UserRole.OWNER],
        current_user,
        db
    )


def can_manage_user_in_organization(
    manager_role: UserRole,
    target_role: UserRole
) -> bool:
    """Check if a user with manager_role can manage a user with target_role"""
    role_hierarchy = {
        UserRole.VIEWER: 0,
        UserRole.MEMBER: 1,
        UserRole.ADMIN: 2,
        UserRole.OWNER: 3
    }
    
    manager_level = role_hierarchy.get(manager_role, -1)
    target_level = role_hierarchy.get(target_role, -1)
    
    # Owners can manage everyone, admins can manage members and viewers
    # Members and viewers cannot manage anyone
    if manager_role == UserRole.OWNER:
        return True
    elif manager_role == UserRole.ADMIN:
        return target_role in [UserRole.MEMBER, UserRole.VIEWER]
    else:
        return False
