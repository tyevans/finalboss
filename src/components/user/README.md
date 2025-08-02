# User Management Components

This directory contains the modularized components for the User Management system.

## Components

### Main Container
- **UserManagement.js** - Main container component that orchestrates all user-related functionality

### Header & Navigation
- **UserManagementHeader.js** - Header with title and invite user button
- **UserTabs.js** - Tab navigation between organization members and all users

### Search & Filters
- **UserSearch.js** - Search input for filtering users by name, email, or username

### Data Display
- **OrganizationMembersView.js** - Grid view for organization members with role management
- **AllUsersView.js** - Grid view for all users with add-to-organization functionality
- **UserCard.js** - Individual user card with avatar, info, and actions
- **UserAvatar.js** - Reusable user avatar component with placeholder support

### Modals
- **InviteUserModal.js** - Modal form for inviting users to organization
- **UserDetailsModal.js** - Detailed view modal for user information and management

## File Structure

```
user/
├── index.js                      # Barrel exports for easy importing
├── UserManagement.js             # Main container
├── UserManagement.css            # Main container styles
├── UserManagementHeader.js       # Header component
├── UserManagementHeader.css      # Header styles
├── UserTabs.js                   # Tab navigation component
├── UserTabs.css                  # Tab navigation styles
├── UserSearch.js                 # Search component
├── UserSearch.css                # Search styles
├── OrganizationMembersView.js    # Members view component
├── OrganizationMembersView.css   # Members view styles
├── AllUsersView.js               # All users view component
├── AllUsersView.css              # All users view styles
├── UserCard.js                   # Individual card component
├── UserCard.css                  # Card styles
├── UserAvatar.js                 # Avatar component
├── UserAvatar.css                # Avatar styles
├── InviteUserModal.js            # Invite modal component
├── InviteUserModal.css           # Invite modal styles
├── UserDetailsModal.js           # Details modal component
├── UserDetailsModal.css          # Details modal styles
└── README.md                     # This file
```

## Usage

### Import the main component:
```javascript
import { UserManagement } from './components/user';
```

### Import specific components:
```javascript
import { 
  UserCard, 
  UserAvatar, 
  InviteUserModal 
} from './components/user';
```

## Component Architecture

### UserManagement (Main Container)
- Manages state for users, organization members, loading, errors
- Handles all API calls and data operations
- Coordinates between child components
- Provides callback functions for user actions

### View Components
- **OrganizationMembersView**: Displays current organization members with role management
- **AllUsersView**: Displays all users with ability to add them to the organization
- Both use UserCard for consistent display

### UserCard
- Flexible component that adapts based on props
- Shows different actions based on context (member vs. all users view)
- Integrates UserAvatar for consistent avatar display

### Modal Components
- **InviteUserModal**: Form for inviting users by email with role selection
- **UserDetailsModal**: Comprehensive user information display with management actions

## Key Features

### Role Management
- Visual role badges with color coding
- Dropdown selectors for role changes
- Role-based action availability

### Search & Filtering
- Real-time search across user data
- Tab-based navigation between views
- Clear search functionality

### Responsive Design
- Grid layouts that adapt to screen size
- Mobile-optimized modal interactions
- Flexible card layouts

## State Management

The main UserManagement component handles all state:
- `users`: All users from API
- `orgMembers`: Current organization members
- `loading`: Loading states for different operations
- `error`: Error message display
- `selectedUser`: Currently selected user for details
- `showInviteForm`: Invite modal visibility
- `searchQuery`: Current search term
- `activeTab`: Current view (members/all-users)

## API Integration

Components interact with the API through callback functions:
- `loadOrganizationMembers()`: Fetch organization members
- `loadAllUsers()`: Fetch all users
- `searchUsers()`: Search users by query
- `handleInviteUser()`: Invite user to organization
- `handleAddUserToOrg()`: Add existing user to organization
- `handleUpdateUserRole()`: Update member role
- `handleRemoveUser()`: Remove user from organization

## Styling

Each component has its own CSS file with:
- Component-specific styles
- Responsive design considerations
- Consistent theming with the main application
- Glass morphism effects and gradients
- Smooth transitions and hover effects
