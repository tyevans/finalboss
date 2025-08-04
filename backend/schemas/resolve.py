"""
Schema forward reference resolution module.
This module ensures all forward references in Pydantic models are properly resolved.
"""

def resolve_forward_references():
    """Resolve all forward references in schemas after all imports are complete."""
    from .user import UserResponse, UserWithOrganizations
    from .organization import OrganizationResponse, OrganizationWithMembers
    from .user_organization import UserOrganizationResponse, UserOrganizationWithDetails
    from .tool import ToolResponse, AgentToolAssignmentResponse, ProjectToolAssignmentResponse
    from .mcp_server import MCPServerResponse, MCPToolResponse
    
    # Resolve forward references
    try:
        UserOrganizationWithDetails.model_rebuild()
        UserWithOrganizations.model_rebuild()
        OrganizationWithMembers.model_rebuild()
        ToolResponse.model_rebuild()
        AgentToolAssignmentResponse.model_rebuild()
        ProjectToolAssignmentResponse.model_rebuild()
        MCPServerResponse.model_rebuild()
        MCPToolResponse.model_rebuild()
    except Exception as e:
        print(f"Warning: Could not resolve forward references: {e}")
