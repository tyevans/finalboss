# Components Directory

This directory contains all React components organized into logical modules for better maintainability and reusability.

## Module Structure

### 🤖 Agent (`./agent/`)
Components for AI agent management and interaction
- Agent cards, grids, and management interfaces
- Agent creation and configuration modals
- Agent fleet management

### 👥 User (`./user/`)
Components for user and member management
- User profiles, cards, and avatars
- User invitation and management modals
- Organization member views

### 🏢 Organization (`./organization/`)
Components for organization management
- Organization creation and configuration
- Member invitation and management
- Organization details and information displays

### 📊 Dashboard (`./dashboard/`)
Components for the main dashboard interface
- Dashboard header and navigation
- Metrics and performance cards
- Activity feeds and welcome sections

### 🔧 Infrastructure (`./infrastructure/`)
Components for backend and infrastructure management
- Inference backend management
- System configuration interfaces

## Usage

You can import components in two ways:

### 1. Direct Module Import (Recommended)
```javascript
// Import from specific modules
import { AgentCard, CreateAgentModal } from './components/agent';
import { UserCard, InviteUserModal } from './components/user';
import { OrganizationList, CreateOrganizationModal } from './components/organization';
```

### 2. Unified Import
```javascript
// Import from main index (imports everything)
import { 
  AgentCard, 
  UserCard, 
  OrganizationList,
  DashboardHeader 
} from './components';
```

## Contributing

When adding new components:

1. Identify the appropriate module or create a new one if needed
2. Add the component files (`.js` and `.css`) to the module directory
3. Export the component in the module's `index.js`
4. Update the module's `README.md` with component documentation
5. Consider updating this main README if adding a new module

## File Organization

Each module follows this structure:
```
module-name/
├── ComponentName.js
├── ComponentName.css
├── index.js          # Module exports
└── README.md         # Module documentation
```
