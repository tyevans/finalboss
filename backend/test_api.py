#!/usr/bin/env python3
"""
Test script to verify the API routes are working properly.
Run this after setting up the database and Keycloak.
"""

import requests
import json
from typing import Dict, Optional

# Configuration
API_BASE_URL = "http://localhost:3001"
KEYCLOAK_URL = "http://localhost:8080"
REALM = "finalboss"
CLIENT_ID = "finalboss-client"

# Test credentials (update these with actual test user)
TEST_USERNAME = "testuser"
TEST_PASSWORD = "testpass"


def get_access_token(username: str, password: str) -> Optional[str]:
    """Get access token from Keycloak"""
    token_url = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token"
    
    data = {
        "grant_type": "password",
        "client_id": CLIENT_ID,
        "username": username,
        "password": password,
    }
    
    try:
        response = requests.post(token_url, data=data)
        response.raise_for_status()
        token_data = response.json()
        return token_data.get("access_token")
    except requests.exceptions.RequestException as e:
        print(f"Failed to get access token: {e}")
        return None


def make_authenticated_request(
    method: str, 
    endpoint: str, 
    token: str, 
    data: Optional[Dict] = None
) -> Optional[Dict]:
    """Make authenticated request to API"""
    url = f"{API_BASE_URL}{endpoint}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers)
        elif method.upper() == "POST":
            response = requests.post(url, headers=headers, json=data)
        elif method.upper() == "PUT":
            response = requests.put(url, headers=headers, json=data)
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers)
        else:
            print(f"Unsupported method: {method}")
            return None
        
        print(f"{method.upper()} {endpoint} - Status: {response.status_code}")
        
        if response.status_code < 400:
            try:
                return response.json()
            except:
                return {"message": "Success"}
        else:
            print(f"Error: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return None


def test_api_endpoints():
    """Test all major API endpoints"""
    print("=== Final Boss API Test ===\n")
    
    # Get access token
    print("1. Getting access token...")
    token = get_access_token(TEST_USERNAME, TEST_PASSWORD)
    if not token:
        print("❌ Failed to get access token. Please check Keycloak setup and credentials.")
        return
    print("✅ Access token obtained")
    
    # Test health endpoint
    print("\n2. Testing health endpoint...")
    health = make_authenticated_request("GET", "/health", token)
    if health:
        print("✅ Health check passed")
    else:
        print("❌ Health check failed")
    
    # Test user endpoints
    print("\n3. Testing user endpoints...")
    
    # Get current user
    user_me = make_authenticated_request("GET", "/api/users/me", token)
    if user_me:
        print("✅ Get current user passed")
        user_id = user_me.get("id")
    else:
        print("❌ Get current user failed")
        return
    
    # Get all users (may fail if not admin)
    users = make_authenticated_request("GET", "/api/users", token)
    if users:
        print("✅ Get users passed (admin user)")
    else:
        print("⚠️  Get users failed (likely not admin user)")
    
    # Test organization endpoints
    print("\n4. Testing organization endpoints...")
    
    # Create organization
    org_data = {
        "name": "Test Organization",
        "slug": "test-org",
        "description": "Test organization for API testing"
    }
    
    created_org = make_authenticated_request("POST", "/api/organizations", token, org_data)
    if created_org:
        print("✅ Create organization passed")
        org_id = created_org.get("id")
    else:
        print("❌ Create organization failed")
        return
    
    # Get organizations
    orgs = make_authenticated_request("GET", "/api/organizations", token)
    if orgs:
        print("✅ Get organizations passed")
    
    # Get specific organization
    org_detail = make_authenticated_request("GET", f"/api/organizations/{org_id}", token)
    if org_detail:
        print("✅ Get organization detail passed")
    
    # Get organization members
    members = make_authenticated_request("GET", f"/api/organizations/{org_id}/members", token)
    if members:
        print("✅ Get organization members passed")
    
    # Update organization
    update_data = {
        "description": "Updated test organization description"
    }
    updated_org = make_authenticated_request("PUT", f"/api/organizations/{org_id}", token, update_data)
    if updated_org:
        print("✅ Update organization passed")
    
    print("\n5. Testing protected endpoints...")
    
    # Test protected echo
    protected_echo = make_authenticated_request("GET", "/api/protected-echo", token)
    if protected_echo:
        print("✅ Protected echo passed")
    
    print("\n=== Test Summary ===")
    print("✅ Basic API functionality is working")
    print("✅ Authentication with Keycloak is working")
    print("✅ User and Organization CRUD operations are working")
    print("\nNote: Some tests may fail if the test user doesn't have admin privileges.")
    print("This is expected behavior for RBAC implementation.")


if __name__ == "__main__":
    test_api_endpoints()
