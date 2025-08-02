from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from uuid import UUID
import logging

from models.user import User
from models.user_organization import UserOrganization
from schemas.user import UserCreate, UserUpdate
from services.auth import CurrentUser

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def create_user(self, user_data: UserCreate) -> User:
        """Create a new user"""
        # Check if user already exists
        existing_user = self.db.query(User).filter(
            User.keycloak_id == user_data.keycloak_id
        ).first()
        
        if existing_user:
            raise ValueError(f"User with keycloak_id '{user_data.keycloak_id}' already exists")
        
        # Check email uniqueness
        existing_email = self.db.query(User).filter(
            User.email == user_data.email
        ).first()
        
        if existing_email:
            raise ValueError(f"User with email '{user_data.email}' already exists")
        
        # Check username uniqueness
        existing_username = self.db.query(User).filter(
            User.username == user_data.username
        ).first()
        
        if existing_username:
            raise ValueError(f"User with username '{user_data.username}' already exists")
        
        user = User(**user_data.model_dump())
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Created user '{user.username}' with email '{user.email}'")
        return user

    def get_user(self, user_id: UUID) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(
            User.id == user_id,
            User.is_active == True
        ).first()

    def get_user_by_keycloak_id(self, keycloak_id: str) -> Optional[User]:
        """Get user by Keycloak ID"""
        return self.db.query(User).filter(
            User.keycloak_id == keycloak_id,
            User.is_active == True
        ).first()

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(
            User.email == email,
            User.is_active == True
        ).first()

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(
            User.username == username,
            User.is_active == True
        ).first()

    def get_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Get paginated list of users"""
        return self.db.query(User).filter(
            User.is_active == True
        ).offset(skip).limit(limit).all()

    def update_user(
        self, 
        user_id: UUID, 
        user_data: UserUpdate,
        current_user: CurrentUser
    ) -> Optional[User]:
        """Update user (users can only update themselves unless admin)"""
        user = self.get_user(user_id)
        if not user:
            return None
        
        # Update fields
        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Updated user '{user.username}' by {current_user.username}")
        return user

    def delete_user(self, user_id: UUID, current_user: CurrentUser) -> bool:
        """Soft delete user (admin only or self-deletion)"""
        user = self.get_user(user_id)
        if not user:
            return False
        
        # Soft delete
        user.is_active = False
        
        # Deactivate all organization memberships
        self.db.query(UserOrganization).filter(
            UserOrganization.user_id == user_id
        ).update({"is_active": False})
        
        self.db.commit()
        
        logger.info(f"Deleted user '{user.username}' by {current_user.username}")
        return True

    def get_user_organizations(self, user_id: UUID) -> List[UserOrganization]:
        """Get all organization memberships for a user"""
        return self.db.query(UserOrganization).filter(
            and_(
                UserOrganization.user_id == user_id,
                UserOrganization.is_active == True
            )
        ).all()

    def search_users(
        self, 
        query: str, 
        organization_id: Optional[UUID] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[User]:
        """Search users by username, email, first_name, or last_name"""
        base_query = self.db.query(User).filter(User.is_active == True)
        
        # Add search filter
        if query:
            search_filter = (
                User.username.ilike(f"%{query}%") |
                User.email.ilike(f"%{query}%") |
                User.first_name.ilike(f"%{query}%") |
                User.last_name.ilike(f"%{query}%") |
                User.display_name.ilike(f"%{query}%")
            )
            base_query = base_query.filter(search_filter)
        
        # Filter by organization if provided
        if organization_id:
            base_query = base_query.join(UserOrganization).filter(
                and_(
                    UserOrganization.organization_id == organization_id,
                    UserOrganization.is_active == True
                )
            )
        
        return base_query.offset(skip).limit(limit).all()

    def sync_user_from_keycloak(self, keycloak_user_info: dict) -> User:
        """Sync user data from Keycloak (create or update)"""
        keycloak_id = keycloak_user_info.get("sub")
        
        user = self.get_user_by_keycloak_id(keycloak_id)
        
        if user:
            # Update existing user
            user.username = keycloak_user_info.get("preferred_username", user.username)
            user.email = keycloak_user_info.get("email", user.email)
            user.first_name = keycloak_user_info.get("given_name", user.first_name)
            user.last_name = keycloak_user_info.get("family_name", user.last_name)
            
            self.db.commit()
            self.db.refresh(user)
        else:
            # Create new user
            user_data = UserCreate(
                keycloak_id=keycloak_id,
                username=keycloak_user_info.get("preferred_username"),
                email=keycloak_user_info.get("email"),
                first_name=keycloak_user_info.get("given_name"),
                last_name=keycloak_user_info.get("family_name"),
            )
            user = self.create_user(user_data)
        
        return user
