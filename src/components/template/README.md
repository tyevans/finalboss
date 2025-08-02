# Project Template Management Components

This directory contains the modularized components for the Project Template Management system.

## Components

### Main Container
- **TemplateManagement.js** - Main container component that orchestrates all template-related functionality

### Header & Navigation
- **TemplateManagementHeader.js** - Header with title and create template button

### Data Display
- **TemplateGrid.js** - Grid view for templates with filtering and management capabilities
- **TemplateCard.js** - Individual template card with icon, info, and actions
- **TemplateFilters.js** - Filter controls for type, category, and visibility

### Modals
- **CreateTemplateModal.js** - Multi-tab modal form for creating new templates
- **TemplateDetailsModal.js** - Detailed view modal for template information and management

## File Structure

```
template/
├── index.js                      # Barrel exports for easy importing
├── TemplateManagement.js         # Main container
├── TemplateManagement.css        # Main container styles
├── TemplateManagementHeader.js   # Header component
├── TemplateFilters.js            # Filter controls component
├── TemplateGrid.js               # Grid display component
├── TemplateCard.js               # Individual card component
├── CreateTemplateModal.js        # Creation modal component
├── TemplateDetailsModal.js       # Details modal component
└── README.md                     # This file
```

## Usage

### Import the main component:
```javascript
import { TemplateManagement } from './components/template';
```

### Or import individual components:
```javascript
import { 
  TemplateCard, 
  TemplateFilters, 
  CreateTemplateModal 
} from './components/template';
```

## Component Architecture

### TemplateManagement (Main Container)
- Manages state for templates, template types, loading, errors
- Handles all API calls and data operations
- Coordinates between child components
- Provides callback functions for template actions

### TemplateCard
- Displays template information with icon, name, type, and metrics
- Shows template features, resources, and usage statistics
- Provides quick actions for activation/deactivation and deletion
- Supports both public and private template visibility

### CreateTemplateModal
- Multi-tab interface for comprehensive template creation
- Tabs: Basic Info, Configuration, Resources, Advanced
- Handles complex form data with arrays and nested objects
- Validates and processes data before submission

### TemplateDetailsModal
- Comprehensive template information display
- Inline editing capabilities for template properties
- Usage statistics and project creation metrics
- System requirements and resource information
- Links to documentation and preview images

## Key Features

### Template Types Support
- 2D World, Chat Bot, Event Processor, Web App
- API Service, Data Pipeline, Game, Workflow, Custom
- Visual icons and type-specific styling

### Resource Management
- Required and optional resources specification
- Supported agent types configuration
- System requirements (CPU, memory)
- Environment variables and deployment config

### Visibility Control
- Public/private template visibility
- Active/inactive status management
- Usage tracking and statistics

### Advanced Filtering
- Filter by template type, category, visibility
- Real-time search and filtering
- Responsive grid layout

## State Management

The main TemplateManagement component handles all state:
- `templates`: All templates from API with applied filters
- `templateTypes`: Available template types from backend
- `templateUsage`: Usage statistics for each template
- `loading`: Loading states for different operations
- `error`: Error message display
- `selectedTemplate`: Currently selected template for details
- `showCreateForm`: Create modal visibility
- `filter*`: Various filter states (type, category, public)

## API Integration

Uses the following API endpoints:
- `getProjectTemplates()` - Fetch templates with filters
- `getTemplateTypes()` - Fetch available template types
- `createProjectTemplate()` - Create new template
- `updateProjectTemplate()` - Update existing template
- `deleteProjectTemplate()` - Delete template
- `getTemplateUsage()` - Get usage statistics

## Styling

Follows the established design system with:
- Consistent card layouts and hover effects
- Template-specific color coding and icons
- Responsive grid layouts
- Status indicators and badges
- Modal interfaces with tabbed navigation

## Template Features

### Template Card Features
- Icon support (URL or fallback emoji)
- Type-specific visual indicators
- Visibility badges (public/private)
- Status indicators (active/inactive)
- Feature tags and resource counts
- Usage metrics display

### Creation Modal Features
- Multi-tab interface for organization
- Comprehensive form validation
- Array field processing (features, resources)
- Public/private visibility toggle
- System requirements specification

### Details Modal Features
- Comprehensive template information
- Inline editing capabilities
- Usage statistics display
- Resource and feature tags
- System requirements grid
- Preview image support
- Documentation links

## Benefits of This Structure

1. **Modularity**: Each component has a single responsibility
2. **Reusability**: Components can be used independently in other parts of the app
3. **Maintainability**: Easier to locate and modify specific functionality
4. **Testing**: Each component can be tested in isolation
5. **Performance**: Smaller components enable better React optimization
6. **Collaboration**: Team members can work on different components simultaneously
7. **Scalability**: Easy to add new template types and features
