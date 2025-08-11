"""ECS-based chat WebSocket endpoints for real-time agent communication."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from uuid import UUID
import uuid
import json
import asyncio
from datetime import datetime

from database import get_db
from services.ecs_agent_service import ECSAgentService
from models.agent_chat_session import AgentChatSession, AgentChatMessage, MessageType
from finalboss.ai.components import AIComponent, AIState
from finalboss.components.message import MessageComponent
from finalboss.components.task import TaskComponent
from finalboss.components.identity import IdentityComponent

router = APIRouter(prefix="/api/v1/ecs", tags=["ecs-chat"])


class ChatWebSocketManager:
    """Manages WebSocket connections for chat sessions."""
    
    def __init__(self):
        self.active_connections: Dict[UUID, WebSocket] = {}
        self.session_entities: Dict[UUID, UUID] = {}  # session_id -> entity_id
    
    async def connect(self, session_id: UUID, websocket: WebSocket):
        """Connect a WebSocket to a chat session."""
        await websocket.accept()
        self.active_connections[session_id] = websocket
    
    def disconnect(self, session_id: UUID):
        """Disconnect a WebSocket from a chat session."""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        if session_id in self.session_entities:
            del self.session_entities[session_id]
    
    async def send_message(self, session_id: UUID, message: Dict[str, Any]):
        """Send a message to a connected client."""
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_json(message)
    
    async def broadcast_to_session(self, session_id: UUID, message: Dict[str, Any]):
        """Broadcast a message to all clients in a session."""
        await self.send_message(session_id, message)


# Global WebSocket manager
ws_manager = ChatWebSocketManager()


def get_next_sequence_number(db: Session, session_id: UUID) -> int:
    """Get the next sequence number for a message in a session."""
    last_message = db.query(AgentChatMessage).filter(
        AgentChatMessage.session_id == session_id
    ).order_by(AgentChatMessage.sequence_number.desc()).first()
    
    if last_message:
        return last_message.sequence_number + 1
    return 1


async def trigger_agent_thinking(entity, service: ECSAgentService, session_id: UUID):
    """Trigger immediate AI processing and thinking for an agent."""
    
    # Get AI component and set to thinking state
    ai_comp = service.world.get_component(entity, AIComponent)
    if ai_comp:
        # Set agent to thinking state to trigger inference
        old_state = ai_comp.state
        ai_comp.state = AIState.THINKING
        ai_comp.last_decision_time = 10.0  # Force immediate processing
        
        # Send thinking state event to WebSocket
        await ws_manager.send_message(session_id, {
            "type": "agent_event",
            "event": "thinking_started",
            "data": {
                "previous_state": old_state.value,
                "current_state": "thinking",
                "timestamp": datetime.utcnow().isoformat()
            }
        })
        
        # Get the AI system and trigger immediate processing
        from finalboss.ai.systems import AISystem
        ai_system = service.world.get_system(AISystem)
        
        if ai_system:
            # Create a thinking event
            identity_comp = service.world.get_component(entity, IdentityComponent)
            agent_name = identity_comp.name if identity_comp else "Agent"
            
            # Store the thinking event
            thinking_event = {
                "type": "thinking",
                "agent_id": str(entity.id),
                "agent_name": agent_name,
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "user_message_received"
            }
            
            # Send thinking event to client
            await ws_manager.send_message(session_id, {
                "type": "inference_event",
                "event": "thinking",
                "data": thinking_event
            })
            
            # Force an immediate world step to process this agent
            try:
                print(f"[TRIGGER] Forcing world step for entity {entity.id}")
                await service.world.step()
                print(f"[TRIGGER] World step completed")
            except Exception as e:
                print(f"[TRIGGER] Error during forced world step: {e}")
                import traceback
                traceback.print_exc()


@router.post("/agents/{agent_id}/activate")
async def activate_agent(
    agent_id: UUID,
    db: Session = Depends(get_db)
):
    """Activate an agent in the ECS world."""
    from models.agent import Agent, AgentStatus
    
    # Get agent from database with inference backend
    from sqlalchemy.orm import joinedload
    agent = db.query(Agent).options(joinedload(Agent.inference_backend)).filter(Agent.id == agent_id).first()
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Get ECS service
    service = ECSAgentService.get_instance(db)
    
    # Check if agent is already in ECS
    if agent_id in service.entity_map:
        return {"message": "Agent already active", "agent_id": str(agent_id)}
    
    # Create ECS entity for the agent
    try:
        entity = await service._create_ecs_entity(agent)
        service.entity_map[agent_id] = entity
        service.agent_map[entity.id] = agent
        
        # Update agent status
        agent.status = AgentStatus.ACTIVE
        db.commit()
        
        return {
            "message": "Agent activated successfully",
            "agent_id": str(agent_id),
            "entity_id": str(entity.id),
            "backend_type": agent.inference_backend.backend_type.value if agent.inference_backend else "dummy"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to activate agent: {str(e)}")


@router.get("/agents/{agent_id}/status")
async def get_agent_status(
    agent_id: UUID,
    db: Session = Depends(get_db)
):
    """Get the status of an agent in the ECS world."""
    service = ECSAgentService.get_instance(db)
    
    if agent_id not in service.entity_map:
        return {
            "agent_id": str(agent_id),
            "is_active": False,
            "state": "inactive"
        }
    
    entity = service.entity_map[agent_id]
    ai_comp = service.world.get_component(entity, AIComponent)
    
    if ai_comp:
        return {
            "agent_id": str(agent_id),
            "entity_id": str(entity.id),
            "is_active": True,
            "state": ai_comp.state.value if hasattr(ai_comp.state, 'value') else str(ai_comp.state),
            "backend_type": getattr(ai_comp, 'backend_type', 'unknown')
        }
    
    return {
        "agent_id": str(agent_id),
        "entity_id": str(entity.id),
        "is_active": True,
        "state": "unknown"
    }


@router.websocket("/chat/sessions/{session_id}/ws")
async def websocket_chat_session(
    websocket: WebSocket,
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time chat with ECS agents."""
    
    # Get session from database
    session = db.query(AgentChatSession).filter(
        AgentChatSession.id == session_id
    ).first()
    
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    
    # Get ECS service
    service = ECSAgentService.get_instance(db)
    
    # Start ECS simulation if needed for chat session
    await service.start_simulation()
    
    # Check if agent is active in ECS
    if session.agent_id not in service.entity_map:
        await websocket.close(code=4005, reason="Agent not active")
        return
    
    entity = service.entity_map[session.agent_id]
    ws_manager.session_entities[session_id] = entity.id
    
    # Connect WebSocket
    await ws_manager.connect(session_id, websocket)
    
    # Send initial connection message
    await ws_manager.send_message(session_id, {
        "type": "connection",
        "status": "connected",
        "session_id": str(session_id),
        "agent_id": str(session.agent_id)
    })
    
    try:
        # Start background task to stream agent responses
        response_task = asyncio.create_task(
            stream_agent_responses(session_id, entity, service, db)
        )
        
        # Handle incoming messages from client
        while True:
            data = await websocket.receive_json()
            await handle_client_message(
                session_id, session.agent_id, entity,
                data, service, db
            )
            
    except WebSocketDisconnect:
        response_task.cancel()
        ws_manager.disconnect(session_id)
    except Exception as e:
        await ws_manager.send_message(session_id, {
            "type": "error",
            "message": str(e)
        })
        response_task.cancel()
        ws_manager.disconnect(session_id)
        await websocket.close()


async def handle_client_message(
    session_id: UUID,
    agent_id: UUID,
    entity,
    data: Dict[str, Any],
    service: ECSAgentService,
    db: Session
):
    """Handle incoming message from client."""
    
    message_type = data.get("type", "message")
    
    if message_type == "message":
        content = data.get("content", "")
        user_id = data.get("user_id")
        
        if not content:
            return
        
        # Save message to database
        chat_message = AgentChatMessage(
            session_id=session_id,
            message_type=MessageType.USER,
            content=content,
            sequence_number=get_next_sequence_number(db, session_id)
        )
        db.add(chat_message)
        db.commit()
        db.refresh(chat_message)
        
        # Send to agent through ECS
        message_comp = service.world.get_component(entity, MessageComponent)
        if message_comp:
            # Check for task delegation intent
            enable_tasks = any(
                keyword in content.lower()
                for keyword in ["create tasks", "delegate", "break down", "plan"]
            )
            
            metadata = {
                "session_id": str(session_id),
                "message_id": str(chat_message.id),
                "user_id": str(user_id) if user_id else None,
                "enable_tasks": enable_tasks,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            message_comp.add_message("user", content, metadata=metadata)
            
            print(f"[MESSAGE] Added message to inbox: {content[:50]}...")
            print(f"[MESSAGE] Inbox size: {len(message_comp.inbox)}")
            print(f"[MESSAGE] Message metadata: {metadata}")
            
            # Notify client that message was received
            await ws_manager.send_message(session_id, {
                "type": "message_received",
                "message_id": str(chat_message.id)
            })
            
            # Trigger immediate AI processing for this agent
            await trigger_agent_thinking(entity, service, session_id)
    
    elif message_type == "create_tasks":
        # Handle task creation request
        tasks = data.get("tasks", [])
        await create_tasks_for_agent(
            session_id, agent_id, entity, tasks, service, db
        )
    
    elif message_type == "typing":
        # Handle typing indicator
        pass  # Could broadcast to other users if needed


async def stream_agent_responses(
    session_id: UUID,
    entity,
    service: ECSAgentService,
    db: Session
):
    """Stream agent responses and events to the WebSocket."""
    
    last_message_count = 0
    streaming_content = ""
    current_message_id = None
    
    print(f"[STREAM] Starting response streaming for session {session_id}")
    
    while session_id in ws_manager.active_connections:
        try:
            # Get agent components
            message_comp = service.world.get_component(entity, MessageComponent)
            task_comp = service.world.get_component(entity, TaskComponent)
            ai_comp = service.world.get_component(entity, AIComponent)
            
            # Check for new messages in outbox
            if message_comp:
                outbox_size = len(message_comp.outbox) if message_comp.outbox else 0
                if outbox_size > 0:
                    print(f"[STREAM] Found {outbox_size} messages in outbox")
                    
                for msg in message_comp.outbox[:] if message_comp.outbox else []:
                    print(f"[STREAM] Checking message metadata: {msg.metadata}")
                    # Check if this is a response to our session OR if no session_id (autonomous)
                    should_stream = (
                        msg.metadata.get("session_id") == str(session_id) or 
                        not msg.metadata.get("session_id")  # Autonomous messages without session_id
                    )
                    
                    if should_stream:
                        print(f"[STREAM] Message matches session or is autonomous, streaming: {msg.content[:50]}...")
                        
                        # Add session_id to metadata for future reference if not present
                        if not msg.metadata.get("session_id"):
                            msg.metadata["session_id"] = str(session_id)
                        
                        # Start streaming response
                        if not current_message_id:
                            # Use the message_id from metadata or generate a new one
                            current_message_id = msg.metadata.get("message_id")
                            if not current_message_id:
                                current_message_id = str(uuid.uuid4())
                            await ws_manager.send_message(session_id, {
                                "type": "message_start",
                                "message_id": current_message_id,
                                "role": "assistant"
                            })
                        
                        # Stream content chunks
                        content = msg.content
                        chunks = [content[i:i+50] for i in range(0, len(content), 50)]
                        
                        for chunk in chunks:
                            await ws_manager.send_message(session_id, {
                                "type": "message_chunk",
                                "content": chunk
                            })
                            await asyncio.sleep(0.02)  # Small delay for streaming effect
                        
                        # Complete message with enhanced metadata
                        message_data = {
                            "type": "message_complete",
                            "message_id": current_message_id,
                            "content": content,
                            "metadata": msg.metadata
                        }
                        
                        # Add visual indicators for different message types
                        if msg.metadata.get("autonomous"):
                            message_data["message_type"] = "autonomous"
                            message_data["action"] = msg.metadata.get("action", "thinking")
                            message_data["state"] = msg.metadata.get("state", "unknown")
                            if msg.metadata.get("tools_used"):
                                message_data["tools_used"] = msg.metadata["tools_used"]
                        else:
                            message_data["message_type"] = "response"
                        
                        await ws_manager.send_message(session_id, message_data)
                        
                        # Save to database
                        try:
                            assistant_message = AgentChatMessage(
                                session_id=session_id,
                                message_type=MessageType.AGENT,
                                content=content,
                                message_metadata=msg.metadata,
                                sequence_number=get_next_sequence_number(db, session_id)
                            )
                            db.add(assistant_message)
                            db.commit()
                            print(f"[STREAM] Saved assistant message to database")
                        except Exception as e:
                            print(f"[STREAM] Error saving message to database: {e}")
                            db.rollback()
                        
                        # Remove from outbox
                        message_comp.outbox.remove(msg)
                        current_message_id = None
                        print(f"[STREAM] Message removed from outbox, streaming complete")
            
            # Stream task events
            if task_comp:
                events = task_comp.get_pending_events()
                for event in events:
                    await ws_manager.send_message(session_id, {
                        "type": "task_event",
                        **event
                    })
                    
                    # If task was created, send special notification
                    if event["type"] == "task_created":
                        await ws_manager.send_message(session_id, {
                            "type": "tasks_created",
                            "count": 1,
                            "data": event.get("data", {})
                        })
            
            # Send AI state updates
            if ai_comp and ai_comp.state:
                state_value = ai_comp.state.value if hasattr(ai_comp.state, 'value') else str(ai_comp.state)
                await ws_manager.send_message(session_id, {
                    "type": "agent_state",
                    "state": state_value,
                    "thinking": state_value == "thinking"
                })
            
            # Small delay to prevent busy-waiting
            await asyncio.sleep(0.1)
            
        except Exception as e:
            print(f"Error in response streaming: {e}")
            await asyncio.sleep(1)


async def create_tasks_for_agent(
    session_id: UUID,
    agent_id: UUID,
    entity,
    tasks: list,
    service: ECSAgentService,
    db: Session
):
    """Create tasks for an agent through the chat interface."""
    
    task_comp = service.world.get_component(entity, TaskComponent)
    
    if not task_comp:
        await ws_manager.send_message(session_id, {
            "type": "error",
            "message": "Agent does not support task delegation"
        })
        return
    
    # Use the task delegation tool
    from finalboss.builtin_tools.task_delegation import TaskDelegationTool
    
    result = await TaskDelegationTool.execute(
        task_component=task_comp,
        tasks=tasks,
        execution_strategy="sequential"
    )
    
    # Send result to client
    await ws_manager.send_message(session_id, {
        "type": "tasks_created",
        "success": result["success"],
        "message": result.get("message", ""),
        "tasks": result.get("tasks", [])
    })
    
    # Save task creation as a system message
    system_message = AgentChatMessage(
        session_id=session_id,
        message_type=MessageType.SYSTEM,
        content=f"Created {len(tasks)} tasks for execution",
        message_metadata={"tasks": tasks},
        sequence_number=get_next_sequence_number(db, session_id)
    )
    db.add(system_message)
    db.commit()


@router.get("/sessions/{session_id}/messages")
async def get_chat_messages(
    session_id: UUID,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Get chat messages for a session."""
    
    messages = db.query(AgentChatMessage).filter(
        AgentChatMessage.session_id == session_id
    ).order_by(AgentChatMessage.created_at.desc()).limit(limit).offset(offset).all()
    
    # Map message_type to role for frontend compatibility
    def message_type_to_role(msg_type):
        if msg_type == MessageType.USER:
            return "user"
        elif msg_type == MessageType.AGENT:
            return "assistant"
        elif msg_type == MessageType.SYSTEM:
            return "system"
        else:
            return msg_type.value
    
    return [
        {
            "id": str(msg.id),
            "role": message_type_to_role(msg.message_type),
            "content": msg.content,
            "metadata": msg.message_metadata,
            "created_at": msg.created_at.isoformat()
        }
        for msg in reversed(messages)
    ]


@router.post("/sessions/{session_id}/clear")
async def clear_chat_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Clear all messages in a chat session."""
    
    db.query(AgentChatMessage).filter(
        AgentChatMessage.session_id == session_id
    ).delete()
    db.commit()
    
    return {"message": "Session cleared"}


@router.get("/active-sessions")
async def get_active_sessions():
    """Get list of active WebSocket sessions."""
    
    return {
        "active_sessions": list(ws_manager.active_connections.keys()),
        "session_entities": {
            str(k): str(v) for k, v in ws_manager.session_entities.items()
        }
    }