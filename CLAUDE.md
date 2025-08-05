# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick Commands

### Frontend (React)
- `npm start` - Start development server (localhost:3000)
- `npm run build` - Build for production
- `npm test` - Run test suite

### Backend (Python/FastAPI)
- `cd backend && ./run_dev.sh` - Start development server (localhost:3001)
- `cd backend && poetry run python main.py` - Alternative server start
- `cd backend && poetry run alembic upgrade head` - Apply database migrations
- `cd backend && poetry run pytest` - Run tests
- `cd backend && poetry run pytest tests/test_specific_file.py` - Run specific test

### Docker Development
- `cd docker && docker-compose up -d` - Start all services (database, cache, keycloak, API)
- `docker-compose -f docker/compose.yml up -d` - Production build

## Architecture Overview

### System Design
This is a **full-stack agent management platform** with a unique **Entity-Component-System (ECS) architecture** for the backend AI processing:

**Frontend**: React 18 SPA with modern hooks, context, and glass morphism design system
**Backend**: FastAPI with Python 3.12+, using both traditional REST API patterns and an innovative ECS framework
**Authentication**: Keycloak SSO integration
**Database**: PostgreSQL with SQLAlchemy/Alembic migrations
**Caching**: Redis for session management

### ECS Framework (backend/finalboss/)
The backend includes a custom **Entity-Component-System framework** for AI agent orchestration:

- **Entities**: Represent agents in the system (`core/entity.py`)
- **Components**: Data containers (Identity, AI state, MCP tools, etc.) (`components/`)
- **Systems**: Processing logic (AI system, lifecycle, movement, etc.) (`systems/`)
- **World**: Central orchestrator managing the ECS simulation (`core/world.py`)

Key ECS files:
- `backend/finalboss/ai/systems.py` - Main AI processing system with modular architecture
- `backend/finalboss/core/world.py` - World orchestration and simulation loop
- `backend/finalboss/orchestration/orchestrator.py` - High-level agent orchestration

### API Structure
**Traditional REST APIs** for CRUD operations:
- `/routers/` - FastAPI route handlers
- `/models/` - SQLAlchemy database models
- `/schemas/` - Pydantic validation schemas
- `/services/` - Business logic layer

**Agent Processing APIs** for AI interactions:
- Agent queries and chat sessions
- Tool execution and MCP server integration
- Real-time WebSocket connections for agent communication

### Frontend Component Architecture
Organized by domain with consolidated components:
- `/components/agent/` - Agent management UI
- `/components/dashboard/` - Modern dashboard with consolidated sidebar
- `/components/organization/` - Multi-tenant organization management
- `/components/project/` - Project-based agent grouping
- `/components/tools/` - Tool management interface

## Development Guidelines

### Python Backend
- Use `poetry run python` for all Python commands
- Database migrations: Use Alembic (`poetry run alembic upgrade head`)
- Consider cascading relationships in SQLAlchemy models
- Tests go in `backend/tests/`, run with `poetry run pytest`
- Strive for 80% coverage, prioritize critical paths

### Frontend Styling
- Follow the design system in `DESIGN_SYSTEM.md`
- Use CSS modules in `/src/styles/` directory
- Follow glass morphism principles (subtle transparency, backdrop-filter)
- Mobile-first responsive design with 8px grid system
- Semantic color usage (success=green, error=red, warning=yellow)

### Code Quality
- Follow influences: Donald Knuth, Martin Fowler, Robert C. Martin for engineering
- Design influences: Jony Ive, Edward Tufte, Mike Bostock
- Market thinking: Nir Eyal, Donald Miller, April Dunford

#### File Length Requirements
- **MANDATORY**: Any file longer than 250 lines (Python .py, CSS .css, JavaScript .js/.jsx) MUST be refactored
- Break large files into smaller, focused modules following single responsibility principle
- Prioritize refactoring over feature addition when files exceed this limit
- Common refactoring patterns:
  - Extract utility functions into separate modules
  - Split large components into smaller, composable pieces
  - Separate CSS into multiple files by feature/component
  - Move complex logic into service/utility files
- This ensures maintainability, testability, and adherence to clean code principles

#### Project Structure Requirements
- **MANDATORY**: Maintain consistent, well-organized project structure
- Follow domain-driven organization patterns:
  - Backend: Group by feature (`/routers/`, `/models/`, `/schemas/`, `/services/`)
  - Frontend: Component-based organization (`/components/domain/`)
  - Shared utilities in dedicated directories (`/utils/`, `/helpers/`)
- Each directory MUST have an `index.js` (frontend) or `__init__.py` (backend) for clean imports
- README files required for complex modules explaining purpose and usage
- Configuration files grouped in root or dedicated `/config/` directories
- No orphaned files - every file should have a clear purpose and location

### Testing Requirements

#### Unit Testing Standards
**Python Backend Testing**:
- **MANDATORY**: All service functions and utilities MUST have unit tests
- Use `pytest` with fixtures for database testing
- Mock external dependencies (LLM calls, HTTP requests) explicitly
- Test coverage minimum: 80% for critical paths, 60% overall
- Location: `backend/tests/` with mirror structure of source
- Naming: `test_*.py` for test files, `test_function_name` for test functions
- Run: `poetry run pytest` or `poetry run pytest tests/specific_test.py`

**React/JavaScript Frontend Testing**:
- **MANDATORY**: All components and utility functions MUST have unit tests  
- Use React Testing Library + Jest for component testing
- Mock API calls using MSW (Mock Service Worker) or jest mocks
- Test user interactions, state changes, and error conditions
- Location: `src/__tests__/` or `*.test.js` alongside components
- Run: `npm test` or `npm test -- --coverage`

#### Integration Testing
**Backend Integration Tests**:
- Test full API endpoints with real database (test DB)
- Include authentication flow testing with mock Keycloak tokens
- Test database migrations and rollbacks
- Location: `backend/tests/integration/`
- Run: `poetry run pytest tests/integration/`

**Frontend Integration Tests**:
- Test component interactions and data flow
- Mock backend API responses with realistic data
- Test routing and navigation flows
- Location: `src/__tests__/integration/`

#### Smoke Testing & End-to-End Requirements

**Keycloak Integration Setup for E2E**:
```bash
# Development Keycloak Setup for Testing
cd docker && docker-compose up -d keycloak

# Test User Creation (via Keycloak Admin or API)
KEYCLOAK_URL=http://localhost:8080
REALM=finalboss
TEST_USER=test@example.com
TEST_PASSWORD=testpassword123

# Environment for E2E Tests
KEYCLOAK_TEST_CLIENT_ID=finalboss-test
KEYCLOAK_TEST_CLIENT_SECRET=your-test-client-secret
```

**E2E Testing Framework**:
- Use Playwright or Cypress for browser automation
- **MANDATORY**: Critical user journeys MUST have smoke tests:
  - Authentication flow (login/logout)
  - Agent creation and management
  - Project creation and navigation
  - Tool execution and chat interactions
- Location: `e2e/` or `tests/e2e/`
- Run: `npm run test:e2e` or `npx playwright test`

**Smoke Test Checklist**:
- [ ] Keycloak authentication works (login/logout)
- [ ] User can access dashboard after authentication
- [ ] Can create and view organizations
- [ ] Can create and manage projects
- [ ] Can create and interact with agents
- [ ] API health endpoints respond correctly
- [ ] Database connections are functional
- [ ] Redis cache is accessible

**CI/CD Testing Pipeline**:
```yaml
# Suggested testing order for CI/CD
1. Unit Tests (Backend + Frontend)
2. Integration Tests (API + Components)  
3. Database Migration Tests
4. Smoke Tests (Core functionality)
5. E2E Tests (Critical user journeys)
```

**Test Data Management**:
- Use factories/fixtures for consistent test data
- Separate test databases for integration tests
- Clean up test data after each test run
- Use realistic but anonymized data for E2E tests

## Key Integration Points

### Authentication Flow
- Keycloak handles SSO with custom themes in `docker/keycloak/themes/finalboss/`
- Frontend uses `AuthContext.js` for auth state management
- Backend validates JWT tokens via `services/auth.py`

### Agent Processing Pipeline
1. **Agent Creation**: REST API creates database records
2. **ECS Registration**: Agents become entities in the ECS world
3. **AI Processing**: `AISystem` processes agent cognition using LLM backends
4. **Tool Execution**: MCP integration for tool calls and external services
5. **State Management**: Results stored in database and ECS components

### Database Schema
Key models and relationships:
- `Organization` → `Project` → `ProjectAgent` (multi-tenant hierarchy)
- `Agent` ← `AgentQuery`, `AgentChatSession` (AI interactions)
- `Tool`, `MCPServer` → agent tool integration
- `InferenceBackend` → LLM provider configuration

## Testing Strategy

### Backend Tests
- Unit tests for services and utilities
- Integration tests for API endpoints  
- Mock LLM responses carefully - be explicit about what's mocked
- Test database operations with proper setup/teardown

### Frontend Tests
- React Testing Library for component tests
- Mock API calls appropriately
- Test user interactions and state management

## Environment Setup

### Required Environment Variables
**Frontend (.env)**:
```
REACT_APP_API_URL=http://localhost:3001
REACT_APP_KEYCLOAK_URL=http://localhost:8080
```

**Backend (.env)**:
```
DATABASE_URL=postgresql://finalboss:finalboss_password@localhost:5432/finalboss
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=finalboss
REDIS_URL=redis://localhost:6379
API_PORT=3001
```

## Common Development Workflows

### Adding New Agent Features
1. Create database model in `models/`
2. Add Pydantic schema in `schemas/`
3. Implement service logic in `services/`
4. Create API routes in `routers/`
5. Add ECS components if needed in `finalboss/components/`
6. Update frontend components in `src/components/agent/`

### Database Changes
1. Modify SQLAlchemy models
2. Generate migration: `cd backend && poetry run alembic revision --autogenerate -m "description"`
3. Review generated migration file
4. Apply: `poetry run alembic upgrade head`

### Adding New Tools
1. Implement tool logic in `backend/finalboss/builtin_tools/` or configure MCP server
2. Register tool in `models/tool.py` and database
3. Update tool execution service in `services/tool_execution_service.py`
4. Add frontend management UI in `components/tools/`

Remember: This platform uniquely combines traditional web development patterns with an innovative ECS architecture for AI agent processing. The ECS framework handles real-time agent cognition while the REST APIs manage traditional CRUD operations.