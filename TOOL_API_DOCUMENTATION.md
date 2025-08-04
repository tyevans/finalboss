# Tool System API Documentation

The Final Boss platform provides a comprehensive tool system that allows organizations to manage, assign, and execute various types of tools for their agents and projects. The tool system is exposed through a RESTful API with the following components:

## Overview

The tool system supports multiple types of tools:
- **Built-in Tools**: Core system tools implemented as Python classes
- **MCP Tools**: Tools from Model Context Protocol (MCP) servers
- **OpenAPI Tools**: Tools from OpenAPI specifications (future)
- **Custom Tools**: User-defined tools (future)

## API Endpoints

### Tools Management (`/api/tools`)

#### Create Tool
```http
POST /api/tools/
```
Create a new tool in the system.

**Request Body:**
```json
{
  "name": "Example Tool",
  "slug": "example-tool", 
  "description": "A sample tool for demonstration",
  "version": "1.0.0",
  "tool_type": "built_in",
  "category": "utility",
  "organization_id": "123e4567-e89b-12d3-a456-426614174000",
  "input_schema": {
    "type": "object",
    "properties": {
      "param1": {"type": "string"},
      "param2": {"type": "integer"}
    }
  },
  "requires_auth": false,
  "timeout_seconds": 30
}
```

#### List Tools
```http
GET /api/tools/?organization_id={uuid}&tool_type={type}&category={category}
```
List all available tools with optional filtering.

**Query Parameters:**
- `organization_id` (optional): Filter by organization
- `tool_type` (optional): Filter by tool type (built_in, mcp, openapi, custom)
- `category` (optional): Filter by category
- `status` (optional): Filter by status (active, deprecated, disabled, archived)
- `is_enabled` (optional): Filter by enabled status
- `search` (optional): Search in name and description
- `skip` (optional): Number of items to skip (default: 0)
- `limit` (optional): Number of items to return (default: 100)

#### Get Tool
```http
GET /api/tools/{tool_id}
```
Get a specific tool by ID.

#### Update Tool
```http
PUT /api/tools/{tool_id}
```
Update tool configuration.

#### Delete Tool
```http
DELETE /api/tools/{tool_id}
```
Delete a tool from the system.

#### Get Tool Metrics
```http
GET /api/tools/{tool_id}/metrics
```
Get usage metrics for a specific tool.

**Response:**
```json
{
  "tool_id": "123e4567-e89b-12d3-a456-426614174000",
  "total_uses": 150,
  "successful_uses": 145,
  "failed_uses": 5,
  "success_rate": 96.7,
  "failure_rate": 3.3,
  "average_execution_time_ms": 250,
  "last_used_at": "2024-08-04T10:30:00Z"
}
```

### Agent Tool Assignments (`/api/agent-tools`)

#### Assign Tool to Agent
```http
POST /api/agent-tools/
```
Assign a tool to an agent with specific configuration.

**Request Body:**
```json
{
  "agent_id": "123e4567-e89b-12d3-a456-426614174000",
  "tool_id": "123e4567-e89b-12d3-a456-426614174001",
  "is_enabled": true,
  "priority": 5,
  "config_overrides": {
    "custom_setting": "value"
  },
  "max_uses_per_hour": 100,
  "assignment_reason": "Required for data analysis tasks"
}
```

#### List Agent Tool Assignments
```http
GET /api/agent-tools/?agent_id={uuid}&tool_id={uuid}
```

#### Get Agent Tools
```http
GET /api/agent-tools/agents/{agent_id}/tools
```
List all tools assigned to a specific agent.

#### Get Tool Agents
```http
GET /api/agent-tools/tools/{tool_id}/agents
```
List all agents that have a specific tool assigned.

### Project Tool Assignments (`/api/project-tools`)

#### Assign Tool to Project
```http
POST /api/project-tools/
```
Assign a tool to a project.

**Request Body:**
```json
{
  "project_id": "123e4567-e89b-12d3-a456-426614174000",
  "tool_id": "123e4567-e89b-12d3-a456-426614174001",
  "is_enabled": true,
  "auto_assign_to_agents": true,
  "config_overrides": {
    "project_specific_setting": "value"
  },
  "monthly_budget_cents": 10000,
  "assignment_reason": "Essential for project workflow"
}
```

#### List Project Tools
```http
GET /api/project-tools/projects/{project_id}/tools
```
List all tools assigned to a specific project.

### MCP Server Management (`/api/mcp-servers`)

#### Create MCP Server
```http
POST /api/mcp-servers/
```
Configure a new MCP server.

**Request Body:**
```json
{
  "organization_id": "123e4567-e89b-12d3-a456-426614174000",
  "name": "External API Server",
  "slug": "external-api-server",
  "description": "MCP server for external API integration",
  "base_url": "https://api.example.com/mcp",
  "transport": "http",
  "auth_type": "api_key",
  "auth_config": {
    "api_key": "your-api-key"
  },
  "supports_tools": true,
  "auto_discover_tools": true
}
```

#### Test MCP Server Connection
```http
POST /api/mcp-servers/{server_id}/test
```
Test connectivity to an MCP server.

#### Discover MCP Tools
```http
POST /api/mcp-servers/{server_id}/discover-tools
```
Discover and register tools from an MCP server.

#### List MCP Server Tools
```http
GET /api/mcp-servers/{server_id}/tools
```
List all tools discovered from a specific MCP server.

### Tool Execution (`/api/tool-execution`)

#### Execute Tool
```http
POST /api/tool-execution/execute
```
Execute a tool with specified parameters.

**Request Body:**
```json
{
  "tool_id": "123e4567-e89b-12d3-a456-426614174000",
  "agent_id": "123e4567-e89b-12d3-a456-426614174001",
  "project_id": "123e4567-e89b-12d3-a456-426614174002",
  "parameters": {
    "input_text": "Hello, world!",
    "format": "json"
  },
  "timeout_seconds": 30
}
```

**Response:**
```json
{
  "success": true,
  "result": {
    "output": "Processed: Hello, world!",
    "format": "json"
  },
  "error": null,
  "execution_time_ms": 250,
  "cost_cents": 5,
  "tool_id": "123e4567-e89b-12d3-a456-426614174000",
  "agent_id": "123e4567-e89b-12d3-a456-426614174001",
  "project_id": "123e4567-e89b-12d3-a456-426614174002"
}
```

#### Get Tool Execution Schema
```http
GET /api/tool-execution/tools/{tool_id}/schema
```
Get the input/output schema for a tool to help with parameter validation.

## Tool Categories

The system supports the following tool categories:

- **communication**: Email, messaging, notifications
- **data**: Database, file operations, data processing
- **integration**: Third-party API integrations
- **automation**: Workflow and task automation
- **analysis**: Analytics and reporting
- **media**: Image, video, audio processing
- **system**: System operations and monitoring
- **development**: Development and deployment tools
- **business**: Business logic and operations
- **utility**: General utility functions
- **other**: Uncategorized tools

## Tool Types

- **built_in**: Core system tools implemented as Python classes
- **mcp**: Tools from Model Context Protocol servers
- **openapi**: Tools from OpenAPI specifications (future)
- **custom**: User-defined tools (future)

## Tool Status

- **active**: Tool is available for use
- **deprecated**: Tool is deprecated but still available
- **disabled**: Tool is temporarily disabled
- **archived**: Tool has been archived

## Authentication & Authorization

All tool API endpoints require authentication via JWT token. Users must have appropriate organization access to:

- View tools (public tools or organization-specific tools)
- Create/modify tools (organization admin/member)
- Assign tools to agents/projects (organization access + agent/project access)
- Execute tools (agent/project access or direct tool access)

## Rate Limiting & Usage Tracking

The tool system includes comprehensive usage tracking:

- Total executions, success/failure rates
- Average execution times
- Cost tracking (per use and monthly budgets)
- Rate limiting (per hour, concurrent executions)
- Agent and project specific usage statistics

## Error Handling

The API returns standard HTTP status codes:

- `200 OK`: Successful operation
- `201 Created`: Resource created successfully
- `204 No Content`: Successful operation with no content
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource conflict (e.g., duplicate assignment)
- `422 Unprocessable Entity`: Validation errors
- `500 Internal Server Error`: Server error

Error responses include detailed error messages:

```json
{
  "detail": "Tool with this slug already exists in the organization"
}
```

## Examples

### Complete Workflow Example

1. **Create a tool:**
```bash
curl -X POST "http://localhost:8000/api/tools/" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Text Processor",
    "slug": "text-processor",
    "description": "Processes text input",
    "tool_type": "built_in",
    "category": "utility",
    "organization_id": "your-org-id"
  }'
```

2. **Assign tool to agent:**
```bash
curl -X POST "http://localhost:8000/api/agent-tools/" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "your-agent-id",
    "tool_id": "tool-id-from-step-1",
    "priority": 5
  }'
```

3. **Execute tool:**
```bash
curl -X POST "http://localhost:8000/api/tool-execution/execute" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_id": "tool-id-from-step-1",
    "agent_id": "your-agent-id",
    "parameters": {
      "text": "Hello, world!"
    }
  }'
```

4. **Check tool metrics:**
```bash
curl -X GET "http://localhost:8000/api/tools/tool-id-from-step-1/metrics" \
  -H "Authorization: Bearer $JWT_TOKEN"
```

This tool system provides a flexible and powerful way to manage and execute tools across your agent and project workflows in the Final Boss platform.
