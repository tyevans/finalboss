from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from keycloak import KeycloakOpenID
from config import settings
from typing import Optional
import logging
import asyncio

# Import routers
from routers import organizations, users, inference_backends, backend_configs, projects, project_agents, project_resources, agent_queries, agent_chat_sessions, tools, agent_tools, project_tools, mcp_servers, tool_execution
from routers import agents_ecs, chat_ecs, agent_tasks

# Resolve forward references in schemas
from schemas.resolve import resolve_forward_references
resolve_forward_references()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Final Boss API",
    description="Agent Management & Orchestration Platform API",
    version="1.0.0"
)

# Include routers
app.include_router(organizations.router)
app.include_router(users.router)
# Traditional agents router removed - consolidated into ECS agents router
app.include_router(inference_backends.router)
app.include_router(backend_configs.router)
app.include_router(projects.router)
app.include_router(project_agents.router)
app.include_router(project_resources.router)
app.include_router(agent_queries.router)
app.include_router(agent_chat_sessions.router, prefix="/api/chat", tags=["Chat Sessions"])
app.include_router(tools.router)
app.include_router(agent_tools.router)
app.include_router(project_tools.router)
app.include_router(mcp_servers.router)
app.include_router(tool_execution.router)

# Include ECS routers
app.include_router(agents_ecs.router)
app.include_router(chat_ecs.router)
app.include_router(agent_tasks.router)

# Include project world and workspace routers
from routers import project_worlds, project_worlds_ws, workspaces
app.include_router(project_worlds.router)
app.include_router(project_worlds_ws.router)
app.include_router(workspaces.router)

# CORS middleware for React app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React app URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keycloak configuration
keycloak_openid = KeycloakOpenID(
    server_url=settings.keycloak_url,
    client_id=settings.keycloak_client_id,
    realm_name=settings.keycloak_realm,
    verify=True
)

# Security scheme
security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Verify JWT token with Keycloak
    """
    token = credentials.credentials
    
    try:
        # Use the async userinfo endpoint - this is the most reliable method
        logger.info("Validating token using Keycloak userinfo endpoint")
        userinfo = await keycloak_openid.a_userinfo(token)
        logger.info(f"Token validated successfully for user: {userinfo.get('preferred_username', 'unknown')}")
        return userinfo
        
    except Exception as e:
        logger.error(f"Token verification failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Startup event - ECS world will be started on-demand
@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("FastAPI application started")
    logger.info("ECS world will be initialized on-demand during chat sessions or orchestration")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "finalboss-api"}

# User info endpoint
@app.get("/api/user/me")
async def get_user_info(token_info: dict = Depends(verify_token)):
    """Get current user information from JWT token"""
    return {
        "sub": token_info.get("sub"),
        "username": token_info.get("preferred_username"),
        "email": token_info.get("email"),
        "first_name": token_info.get("given_name"),
        "last_name": token_info.get("family_name"),
        "roles": token_info.get("realm_access", {}).get("roles", []),
        "email_verified": token_info.get("email_verified", False)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level="info"
    )
