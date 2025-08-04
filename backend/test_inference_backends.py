#!/usr/bin/env python3
"""
Simple test script to check if inference backends exist in the database
"""

import asyncio
from sqlalchemy.orm import Session
from database import get_db
from models.inference_backend import InferenceBackend
from models.organization import Organization

def main():
    # Get database session
    db = next(get_db())
    
    try:
        # Count total inference backends
        total_backends = db.query(InferenceBackend).count()
        print(f"Total inference backends in database: {total_backends}")
        
        # List all backends with their organization info
        backends = db.query(InferenceBackend).all()
        
        if backends:
            print("\nInference backends:")
            for backend in backends:
                org = db.query(Organization).filter(Organization.id == backend.organization_id).first()
                print(f"  - ID: {backend.id}")
                print(f"    Name: {backend.name}")
                print(f"    Type: {backend.backend_type}")
                print(f"    Status: {backend.status}")
                print(f"    Organization: {org.name if org else 'Unknown'} ({backend.organization_id})")
                print(f"    Created: {backend.created_at}")
                print()
        else:
            print("No inference backends found.")
            
        # Also check organizations
        total_orgs = db.query(Organization).count()
        print(f"Total organizations in database: {total_orgs}")
        
        orgs = db.query(Organization).all()
        if orgs:
            print("\nOrganizations:")
            for org in orgs:
                backend_count = db.query(InferenceBackend).filter(InferenceBackend.organization_id == org.id).count()
                print(f"  - {org.name} ({org.id}) - {backend_count} backends")
    
    finally:
        db.close()

if __name__ == "__main__":
    main()
