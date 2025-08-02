#!/usr/bin/env python3
"""
Database migration script to run Alembic migrations and seed initial data.
Run this script to set up the database for the Final Boss API.
"""

import subprocess
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import logging
import os

# Import models to ensure they're registered with SQLAlchemy
from models.user import User
from models.organization import Organization
from models.user_organization import UserOrganization, UserRole
from database import Base
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_alembic_migrations():
    """Run Alembic migrations to create/update database schema"""
    logger.info("Running Alembic migrations...")
    
    try:
        # Check if alembic is initialized
        if not os.path.exists("alembic"):
            logger.error("Alembic not initialized. Please run 'alembic init alembic' first.")
            return False
        
        # Run alembic upgrade to head
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )
        
        if result.returncode == 0:
            logger.info("✅ Alembic migrations completed successfully")
            if result.stdout:
                logger.info(f"Alembic output: {result.stdout}")
            return True
        else:
            logger.error(f"❌ Alembic migration failed: {result.stderr}")
            return False
            
    except FileNotFoundError:
        logger.error("❌ Alembic not found. Please install alembic: pip install alembic")
        return False
    except Exception as e:
        logger.error(f"❌ Error running Alembic migrations: {e}")
        return False


def generate_migration(message: str = None):
    """Generate a new Alembic migration"""
    if not message:
        message = input("Enter migration message: ").strip()
        if not message:
            logger.error("Migration message is required")
            return False
    
    logger.info(f"Generating new migration: {message}")
    
    try:
        result = subprocess.run(
            ["alembic", "revision", "--autogenerate", "-m", message],
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )
        
        if result.returncode == 0:
            logger.info("✅ Migration generated successfully")
            if result.stdout:
                logger.info(f"Alembic output: {result.stdout}")
            return True
        else:
            logger.error(f"❌ Failed to generate migration: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error generating migration: {e}")
        return False


def create_tables():
    """Create all database tables"""
    logger.info("Creating database tables...")
    
    # Create engine
    engine = create_engine(settings.database_url)
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    logger.info("✅ Database tables created successfully")


def seed_initial_data():
    """Seed database with initial data if needed"""
    logger.info("Checking for initial data...")
    
    # Create engine and session
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Check if any organizations exist
        org_count = db.query(Organization).count()
        user_count = db.query(User).count()
        
        logger.info(f"Found {org_count} organizations and {user_count} users")
        
        if org_count == 0 and user_count == 0:
            logger.info("No data found. Database is ready for first user registration.")
        else:
            logger.info("Existing data found. Database is ready.")
            
    except Exception as e:
        logger.error(f"Error checking initial data: {e}")
    finally:
        db.close()


def main():
    """Main migration function"""
    logger.info("=== Final Boss Database Migration ===")
    
    try:
        # Check Alembic status first
        check_alembic_status()
        
        # Run Alembic migrations
        migration_success = run_alembic_migrations()
        
        if not migration_success:
            logger.error("❌ Migration failed. Please check the errors above.")
            sys.exit(1)
        
        # Seed initial data
        seed_initial_data()
        
        logger.info("✅ Database migration completed successfully")
        logger.info("\nNext steps:")
        logger.info("1. Start the FastAPI server: python main.py")
        logger.info("2. Ensure Keycloak is running and configured")
        logger.info("3. Test the API endpoints")
        
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        raise


if __name__ == "__main__":
    main()
