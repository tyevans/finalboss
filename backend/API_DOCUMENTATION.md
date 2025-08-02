# Final Boss API - RBAC Routers

This document describes the FastAPI routers for Organizations and Users with comprehensive Role-Based Access Control (RBAC) integration with Keycloak.

## Overview

The API provides two main resource endpoints:
- `/api/organizations` - Organization management with multi-tenancy support
- `/api/users` - User management with Keycloak integration

## Authentication & Authorization

### Keycloak Integration
- JWT tokens are validated against Keycloak
- User information is automatically synced from Keycloak to local database
- Realm roles from Keycloak are used for global permissions
- Organization-specific roles are managed locally

### Role Hierarchy

**Keycloak Realm Roles:**
- `admin` - Global administrator with full access to all users and organizations

**Organization Roles:**
- `owner` - Full control including organization deletion
- `admin` - Full control except organization deletion
- `member` - Standard user access
- `viewer` - Read-only access

### Permission Matrix

| Action | Owner | Admin | Member | Viewer | Realm Admin |
|--------|-------|-------|---------|---------|-------------|
| View org details | ✓ | ✓ | ✓ | ✓ | ✓ |
| Update org | ✓ | ✓ | ✗ | ✗ | ✓ |
| Delete org | ✓ | ✗ | ✗ | ✗ | ✓ |
| View members | ✓ | ✓ | ✓ | ✓ | ✓ |
| Add members | ✓ | ✓ | ✗ | ✗ | ✓ |
| Remove members | ✓ | ✓* | ✗ | ✗ | ✓ |
| Promote to admin | ✓ | ✗ | ✗ | ✗ | ✓ |
| Self-remove | ✓ | ✓ | ✓ | ✓ | ✓ |

*Admins can only manage members and viewers, not other admins or owners.

## Organizations API

### Endpoints

#### `POST /api/organizations`
Create a new organization. Creator automatically becomes owner.

**Request Body:**
```json
{
  "name": "My Organization",
  "slug": "my-org",
  "description": "Organization description",
  "logo_url": "https://example.com/logo.png",
  "website_url": "https://example.com",
  "subscription_tier": "free",
  "max_users": 10
}
```

**Requirements:** Valid JWT token

#### `GET /api/organizations`
Get all organizations the current user belongs to.

**Requirements:** Valid JWT token

#### `GET /api/organizations/{organization_id}`
Get organization details.

**Requirements:** Organization membership (any role)

#### `PUT /api/organizations/{organization_id}`
Update organization details.

**Requirements:** Admin or Owner role in organization

#### `DELETE /api/organizations/{organization_id}`
Soft delete organization.

**Requirements:** Owner role in organization

#### `GET /api/organizations/{organization_id}/members`
Get all organization members.

**Requirements:** Organization membership (any role)

#### `POST /api/organizations/{organization_id}/members/{user_id}`
Add user to organization with specified role.

**Query Parameters:**
- `role`: one of `owner`, `admin`, `member`, `viewer`

**Requirements:** Admin or Owner role, with role hierarchy restrictions

#### `PUT /api/organizations/{organization_id}/members/{user_id}`
Update user role in organization.

**Request Body:**
```json
{
  "role": "admin"
}
```

**Requirements:** Admin or Owner role, with role hierarchy restrictions

#### `DELETE /api/organizations/{organization_id}/members/{user_id}`
Remove user from organization.

**Requirements:** Admin/Owner role for removing others, or self-removal

#### `POST /api/organizations/{organization_id}/invite`
Invite user to organization via email.

**Request Body:**
```json
{
  "email": "user@example.com",
  "role": "member"
}
```

**Requirements:** Admin or Owner role

## Users API

### Endpoints

#### `POST /api/users`
Create a new user (admin operation).

**Request Body:**
```json
{
  "keycloak_id": "user-keycloak-id",
  "username": "johndoe",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Requirements:** `admin` realm role

#### `GET /api/users/me`
Get current user information.

**Requirements:** Valid JWT token

#### `PUT /api/users/me`
Update current user information.

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "display_name": "Johnny",
  "bio": "Software developer",
  "timezone": "UTC",
  "language": "en"
}
```

**Requirements:** Valid JWT token

#### `GET /api/users`
Get paginated list of users.

**Query Parameters:**
- `skip`: offset for pagination (default: 0)
- `limit`: max results (default: 100, max: 1000)
- `search`: search term for name/email
- `organization_id`: filter by organization membership

**Requirements:** 
- `admin` realm role for global search
- Organization membership for organization-specific search

#### `GET /api/users/{user_id}`
Get user by ID.

**Requirements:** `admin` realm role or self-access

#### `PUT /api/users/{user_id}`
Update user.

**Requirements:** `admin` realm role or self-access

#### `DELETE /api/users/{user_id}`
Soft delete user.

**Requirements:** `admin` realm role or self-deletion

#### `GET /api/users/{user_id}/organizations`
Get user's organization memberships.

**Requirements:** `admin` realm role or self-access

#### `POST /api/users/search`
Search users by name, email, or username.

**Request Body:**
```json
{
  "search": "john",
  "organization_id": "optional-org-id",
  "skip": 0,
  "limit": 100
}
```

**Requirements:**
- `admin` realm role for global search
- Organization membership for organization-specific search

## Error Responses

The API uses standard HTTP status codes:

- `200` - Success
- `201` - Created
- `204` - No Content (for deletions)
- `400` - Bad Request (validation errors)
- `401` - Unauthorized (invalid/missing token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `500` - Internal Server Error

Example error response:
```json
{
  "detail": "Insufficient permissions in organization. Required roles: ['admin', 'owner']"
}
```

## Security Features

1. **JWT Token Validation**: All endpoints require valid Keycloak JWT tokens
2. **Role-Based Authorization**: Fine-grained permissions based on Keycloak realm roles and organization roles
3. **Resource Isolation**: Users can only access organizations they belong to
4. **Audit Trail**: All operations are logged with user information
5. **Soft Deletion**: Resources are soft-deleted to maintain data integrity
6. **Input Validation**: Comprehensive validation using Pydantic schemas

## Database Models

The system uses three main models:

1. **User**: Stores local user data linked to Keycloak users
2. **Organization**: Multi-tenant organization structure
3. **UserOrganization**: Many-to-many relationship with roles

## Development Notes

- Auto-sync users from Keycloak on first access
- Slug generation for organizations (URL-friendly)
- Comprehensive error handling and logging
- Type hints and documentation throughout
- Pydantic schemas for request/response validation
- SQLAlchemy for database operations with proper session management
