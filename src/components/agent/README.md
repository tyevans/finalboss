# Agent Management Components

This directory contains the modularized components for the Agent Management system.

## Components

### Main Container
- **AgentManagement.js** - Main container component that orchestrates all agent-related functionality

### Header & Navigation
- **AgentManagementHeader.js** - Header with title and create agent button

### Filters & Controls
- **AgentFilters.js** - Status and type filtering controls with refresh button

### Data Display
- **AgentGrid.js** - Grid layout for displaying agent cards with empty state handling
- **AgentCard.js** - Individual agent card with stats, health indicators, and quick actions

### Modals
- **CreateAgentModal.js** - Modal form for creating new agents
- **AgentDetailsModal.js** - Detailed view modal for agent information and management

## File Structure

```
agent/
├── index.js                      # Barrel exports for easy importing
├── AgentManagement.js            # Main container
├── AgentManagement.css           # Main container styles
├── AgentManagementHeader.js      # Header component
├── AgentManagementHeader.css     # Header styles
├── AgentFilters.js               # Filters component
├── AgentFilters.css              # Filters styles
├── AgentGrid.js                  # Grid layout component
├── AgentGrid.css                 # Grid styles
├── AgentCard.js                  # Individual card component
├── AgentCard.css                 # Card styles
├── CreateAgentModal.js           # Create modal component (uses global modal system)
├── AgentDetailsModal.js          # Details modal component
├── AgentDetailsModal.css         # Details modal styles
└── README.md                     # This file
```

## Usage

### Import the main component:
```javascript
import { AgentManagement } from './components/agent';
```

### Or import individual components:
```javascript
import { 
  AgentCard, 
  AgentFilters, 
  CreateAgentModal 
} from './components/agent';
```

## Benefits of This Structure

1. **Modularity**: Each component has a single responsibility
2. **Reusability**: Components can be used independently in other parts of the app
3. **Maintainability**: Easier to locate and modify specific functionality
4. **Testing**: Each component can be tested in isolation
5. **Performance**: Smaller components enable better React optimization
6. **Collaboration**: Team members can work on different components simultaneously

## Component Responsibilities

- **AgentManagement**: State management, API calls, coordination
- **AgentManagementHeader**: Display title and main actions
- **AgentFilters**: Handle filtering logic and UI
- **AgentGrid**: Layout and empty state management
- **AgentCard**: Display individual agent data and quick actions
- **CreateAgentModal**: Form handling for agent creation
- **AgentDetailsModal**: Detailed view and advanced agent management
