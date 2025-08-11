"""
API routes for agent chat sessions.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import Optional, List, Dict
from uuid import UUID
import json
import logging
from datetime import datetime

from database import get_db
from models.user import User
from models.organization import Organization
from models.user_organization import UserOrganization
from services.agent_chat_session_service import AgentChatSessionService
from services.auth import get_current_user, CurrentUser
from schemas.agent_chat_session import (
    AgentChatSessionCreate,
    AgentChatSessionUpdate,
    AgentChatSessionResponse,
    AgentChatSessionList,
    AgentChatMessageResponse,
    ChatMessageQuery,
    ChatMessageQueryResponse,
    PaginatedChatSessions,
    ChatSessionFilter,
    ChatSessionStats,
    UserChatStats,
    ChatSessionStatus,
    WebSocketChatMessage,
    WebSocketEvent,
    WebSocketEventType,
    WebSocketError
)

router = APIRouter()
logger = logging.getLogger(__name__)


# Custom JSON encoder for WebSocket messages
class WebSocketJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles UUID and datetime objects."""
    
    def default(self, o):
        if isinstance(o, UUID):
            return str(o)
        elif isinstance(o, datetime):
            return o.isoformat()
        return super().default(o)


class WebSocketConnectionManager:
    """Manages WebSocket connections for chat sessions."""
    
    def __init__(self):
        self.active_connections: Dict[UUID, WebSocket] = {}
        self.session_users: Dict[UUID, UUID] = {}  # session_id -> user_id mapping
    
    async def connect(self, websocket: WebSocket, session_id: UUID, user_id: UUID):
        """Connect a WebSocket to a session."""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.session_users[session_id] = user_id
        logger.info(f"WebSocket connected for session {session_id}, user {user_id}")
    
    def disconnect(self, session_id: UUID):
        """Disconnect a WebSocket from a session."""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        if session_id in self.session_users:
            del self.session_users[session_id]
        logger.info(f"WebSocket disconnected for session {session_id}")
    
    async def send_message(self, session_id: UUID, message: dict):
        """Send a message to a specific session."""
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_text(json.dumps(message, cls=WebSocketJSONEncoder))
    
    def is_connected(self, session_id: UUID) -> bool:
        """Check if a session has an active WebSocket connection."""
        return session_id in self.active_connections


# Global connection manager instance
connection_manager = WebSocketConnectionManager()


def get_session_organization(session_id: UUID, user_id: UUID, db: Session) -> UUID:
    """Get the organization ID for a session, verifying user access."""
    from models.agent_chat_session import AgentChatSession
    
    session = db.query(AgentChatSession).filter(
        AgentChatSession.id == session_id,
        AgentChatSession.user_id == user_id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    return session.organization_id


@router.post("/sessions", response_model=AgentChatSessionResponse)
async def create_chat_session(
    session_data: AgentChatSessionCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new chat session with an agent."""
    # Get the agent to verify organization
    from models.agent import Agent
    agent = db.query(Agent).filter(Agent.id == session_data.agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Verify user has access to this organization
    from models.user_organization import UserOrganization
    user_org = db.query(UserOrganization).filter(
        UserOrganization.user_id == current_user.id,
        UserOrganization.organization_id == agent.organization_id
    ).first()
    
    if not user_org:
        raise HTTPException(status_code=403, detail="Access denied to this organization")
    
    service = AgentChatSessionService(db)
    try:
        return service.create_session(current_user.id, agent.organization_id, session_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/sessions", response_model=PaginatedChatSessions)
async def list_chat_sessions(
    agent_id: Optional[UUID] = Query(None, description="Filter by agent ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search in title or description"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=100, description="Items per page"),
    organization_id: Optional[UUID] = Query(None, description="Organization ID"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List chat sessions for the current user."""
    service = AgentChatSessionService(db)
    
    # If organization_id is provided, verify user has access
    if organization_id:
        from models.user_organization import UserOrganization
        user_org = db.query(UserOrganization).filter(
            UserOrganization.user_id == current_user.id,
            UserOrganization.organization_id == organization_id
        ).first()
        if not user_org:
            raise HTTPException(status_code=403, detail="Access denied to this organization")
        org_id = organization_id
    else:
        # Get user's first organization
        from models.user_organization import UserOrganization
        user_org = db.query(UserOrganization).filter(
            UserOrganization.user_id == current_user.id
        ).first()
        if not user_org:
            raise HTTPException(status_code=404, detail="User not associated with any organization")
        org_id = user_org.organization_id
    
    # Build filters
    filters = ChatSessionFilter()
    if agent_id:
        filters.agent_id = agent_id
    if status:
        try:
            filters.status = ChatSessionStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    if search:
        filters.search = search
    
    return service.list_user_sessions(
        current_user.id, 
        org_id, 
        filters, 
        page, 
        per_page
    )


@router.get("/sessions/{session_id}", response_model=AgentChatSessionResponse)
async def get_chat_session(
    session_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific chat session."""
    org_id = get_session_organization(session_id, current_user.id, db)
    service = AgentChatSessionService(db)
    session = service.get_session(session_id, current_user.id, org_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    return session


@router.put("/sessions/{session_id}", response_model=AgentChatSessionResponse)
async def update_chat_session(
    session_id: UUID,
    update_data: AgentChatSessionUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a chat session."""
    org_id = get_session_organization(session_id, current_user.id, db)
    service = AgentChatSessionService(db)
    session = service.update_session(session_id, current_user.id, org_id, update_data)
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    return session


@router.post("/sessions/{session_id}/archive")
async def archive_chat_session(
    session_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Archive a chat session."""
    org_id = get_session_organization(session_id, current_user.id, db)
    service = AgentChatSessionService(db)
    success = service.archive_session(session_id, current_user.id, org_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Chat session not found or cannot be archived")
    
    return {"message": "Session archived successfully"}


@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a chat session."""
    org_id = get_session_organization(session_id, current_user.id, db)
    service = AgentChatSessionService(db)
    success = service.delete_session(session_id, current_user.id, org_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    return {"message": "Session deleted successfully"}


@router.post("/sessions/{session_id}/regenerate-title")
async def regenerate_session_title(
    session_id: UUID,
    inference_backend_id: Optional[UUID] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Regenerate the title for a chat session based on its content."""
    from models.agent_chat_session import AgentChatSession, AgentChatMessage, MessageType
    
    # Get the session
    session = db.query(AgentChatSession).filter(
        AgentChatSession.id == session_id,
        AgentChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    # Get the first user message from the session
    first_message = db.query(AgentChatMessage).filter(
        AgentChatMessage.session_id == session_id,
        AgentChatMessage.message_type == MessageType.USER
    ).order_by(AgentChatMessage.sequence_number).first()
    
    if not first_message:
        raise HTTPException(status_code=400, detail="No messages found in session")
    
    service = AgentChatSessionService(db)
    
    try:
        # Generate new title using LLM
        new_title = await service._generate_title_with_llm(
            session, 
            first_message.content,
            inference_backend_id
        )
        
        # Update the session with the new title
        session.title = new_title
        db.commit()
        db.refresh(session)
        
        return {"title": new_title, "session_id": str(session_id)}
    except Exception as e:
        logger.error(f"Failed to regenerate title for session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to regenerate title: {str(e)}")


@router.post("/sessions/message", response_model=ChatMessageQueryResponse)
async def send_message(
    message_data: ChatMessageQuery,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message in a chat session and get the agent's response."""
    # Get organization from the session
    org_id = get_session_organization(message_data.session_id, current_user.id, db)
    service = AgentChatSessionService(db)
    try:
        return await service.send_message(current_user.id, org_id, message_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@router.get("/sessions/{session_id}/messages", response_model=List[AgentChatMessageResponse])
async def get_session_messages(
    session_id: UUID,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(100, ge=1, le=500, description="Messages per page"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get messages for a specific chat session."""
    service = AgentChatSessionService(db)
    try:
        # Get the organization_id from the session itself
        from models.agent_chat_session import AgentChatSession
        session = db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise ValueError("Session not found or access denied")
        
        return service.get_session_messages(
            session_id, 
            current_user.id, 
            session.organization_id, 
            page, 
            per_page
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/sessions/{session_id}/stats", response_model=ChatSessionStats)
async def get_session_stats(
    session_id: UUID,
    organization_id: UUID = Query(..., description="Organization ID"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get statistics for a specific chat session."""
    service = AgentChatSessionService(db)
    stats = service.get_session_stats(session_id, current_user.id, organization_id)
    
    if not stats:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    return stats


@router.get("/stats", response_model=UserChatStats)
async def get_user_chat_stats(
    organization_id: UUID = Query(..., description="Organization ID"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get chat statistics for the current user."""
    service = AgentChatSessionService(db)
    return service.get_user_chat_stats(current_user.id, organization_id)


async def authenticate_websocket_user(token: str, db: Session):
    """Authenticate user from WebSocket token parameter."""
    from services.auth import keycloak_openid
    
    try:
        # Verify token with Keycloak
        userinfo = keycloak_openid.userinfo(token)
        keycloak_id = userinfo.get("sub")
        
        if not keycloak_id:
            return None, None
            
        # Get user from database
        user = db.query(User).filter(User.keycloak_id == keycloak_id).first()
        if not user:
            return None, None
            
        # Get user's primary organization (first one for now)
        user_org = db.query(UserOrganization).filter(
            UserOrganization.user_id == user.id
        ).first()
        
        if not user_org:
            return user, None
            
        organization = db.query(Organization).filter(
            Organization.id == user_org.organization_id
        ).first()
        
        return user, organization
        
    except Exception as e:
        logger.error(f"WebSocket authentication failed: {str(e)}")
        return None, None


@router.websocket("/sessions/{session_id}/ws")
async def websocket_chat(
    websocket: WebSocket, 
    session_id: UUID,
    token: str = Query(None, description="JWT authentication token"),
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time chat streaming with Ollama and other backends."""
    
    # Authenticate user from token
    if not token:
        await websocket.accept()
        error_event = WebSocketError(
            error_type="AuthenticationError",
            error_message="Authentication token required",
            session_id=session_id
        )
        await websocket.send_text(json.dumps(error_event.dict(), cls=WebSocketJSONEncoder))
        await websocket.close(code=1008)
        return
    
    current_user, current_org = await authenticate_websocket_user(token, db)
    
    if not current_user or not current_org:
        await websocket.accept()
        error_event = WebSocketError(
            error_type="AuthenticationError",
            error_message="Invalid authentication token or user not found",
            session_id=session_id
        )
        await websocket.send_text(json.dumps(error_event.dict(), cls=WebSocketJSONEncoder))
        await websocket.close(code=1008)
        return
    
    service = AgentChatSessionService(db)
    
    # Validate session access
    if not service.validate_websocket_session(session_id, current_user.id, current_org.id):
        await websocket.accept()
        error_event = WebSocketError(
            error_type="SessionNotFound",
            error_message="Chat session not found or access denied",
            session_id=session_id
        )
        await websocket.send_text(json.dumps(error_event.dict(), cls=WebSocketJSONEncoder))
        await websocket.close(code=1008)
        return
    
    # Connect to the session
    await connection_manager.connect(websocket, session_id, current_user.id)
    
    # Send connection confirmation
    connection_event = WebSocketEvent(
        event_type=WebSocketEventType.CONNECTION_STATUS,
        session_id=session_id,
        data={"status": "connected", "message": "WebSocket connection established"}
    )
    await connection_manager.send_message(session_id, connection_event.dict())
    
    try:
        while True:
            # Wait for messages from the client
            data = await websocket.receive_text()
            
            try:
                # Parse the incoming message
                message_data = json.loads(data)
                
                # Handle heartbeat messages
                if message_data.get("type") == "heartbeat":
                    heartbeat_event = WebSocketEvent(
                        event_type=WebSocketEventType.HEARTBEAT,
                        session_id=session_id,
                        data={"timestamp": message_data.get("timestamp")}
                    )
                    await connection_manager.send_message(session_id, heartbeat_event.dict())
                    continue
                
                # Extract the actual message data (frontend sends it nested under 'data')
                if message_data.get("type") == "chat_message" and "data" in message_data:
                    chat_data = message_data["data"]
                else:
                    chat_data = message_data
                
                # Validate message structure
                if "message" not in chat_data:
                    error_event = WebSocketError(
                        error_type="InvalidMessage",
                        error_message="Message field is required",
                        session_id=session_id
                    )
                    await connection_manager.send_message(session_id, error_event.dict())
                    continue
                
                # Create WebSocket message object
                websocket_message = WebSocketChatMessage(
                    session_id=session_id,
                    message=chat_data["message"],
                    inference_backend_id=chat_data.get("inference_backend_id"),
                    temperature=chat_data.get("temperature"),
                    max_tokens=chat_data.get("max_tokens"),
                    include_memory=chat_data.get("include_memory", True),
                    stream=True
                )
                
                # Send typing indicator
                typing_event = WebSocketEvent(
                    event_type=WebSocketEventType.TYPING_START,
                    session_id=session_id,
                    data={"agent_typing": True}
                )
                await connection_manager.send_message(session_id, typing_event.dict())
                
                # Process the streaming message
                async for chunk_data in service.send_streaming_message(
                    current_user.id, 
                    current_org.id, 
                    websocket_message
                ):
                    await connection_manager.send_message(session_id, chunk_data)
                
                # Send typing stopped indicator
                typing_stop_event = WebSocketEvent(
                    event_type=WebSocketEventType.TYPING_STOP,
                    session_id=session_id,
                    data={"agent_typing": False}
                )
                await connection_manager.send_message(session_id, typing_stop_event.dict())
                
            except json.JSONDecodeError:
                error_event = WebSocketError(
                    error_type="InvalidJSON",
                    error_message="Invalid JSON format",
                    session_id=session_id
                )
                await connection_manager.send_message(session_id, error_event.dict())
                
            except Exception as e:
                logger.error(f"Error processing WebSocket message for session {session_id}: {str(e)}")
                error_event = WebSocketError(
                    error_type="ProcessingError",
                    error_message=f"Error processing message: {str(e)}",
                    session_id=session_id
                )
                await connection_manager.send_message(session_id, error_event.dict())
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"Unexpected WebSocket error for session {session_id}: {str(e)}")
    finally:
        # Clean up resources
        connection_manager.disconnect(session_id)
        await service.cleanup()
