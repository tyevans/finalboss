"""WebSocket endpoints for real-time project world events."""

import asyncio
import json
from typing import Dict, Set
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
import structlog

from database import get_db
from models.project import Project
from services.project_world_service import ProjectWorldService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws", tags=["websocket"])

# Track active WebSocket connections per project
project_connections: Dict[UUID, Set[WebSocket]] = {}
connection_lock = asyncio.Lock()


@router.websocket("/projects/{project_id}/world")
async def project_world_websocket(
    websocket: WebSocket,
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time project world events."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        await websocket.close(code=4004, reason="Project not found")
        return
    
    await websocket.accept()
    
    # Add connection to tracking
    async with connection_lock:
        if project_id not in project_connections:
            project_connections[project_id] = set()
        project_connections[project_id].add(websocket)
    
    logger.info(
        "WebSocket connection established",
        project_id=str(project_id),
        total_connections=len(project_connections.get(project_id, set()))
    )
    
    try:
        # Send initial world state
        world_service = ProjectWorldService()
        initial_state = world_service.get_project_world_state(project_id)
        if initial_state:
            await websocket.send_json({
                "type": "world_state",
                "data": initial_state
            })
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages with timeout for periodic state updates
                message = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=5.0  # 5 second timeout for periodic updates
                )
                
                # Parse and handle client messages
                try:
                    data = json.loads(message)
                    await handle_client_message(websocket, project_id, data, db)
                except json.JSONDecodeError:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Invalid JSON format"
                    })
                    
            except asyncio.TimeoutError:
                # Send periodic state update
                state = world_service.get_project_world_state(project_id)
                if state:
                    await websocket.send_json({
                        "type": "world_update",
                        "data": state
                    })
                    
    except WebSocketDisconnect:
        logger.info(
            "WebSocket disconnected",
            project_id=str(project_id)
        )
    except Exception as e:
        logger.error(
            "WebSocket error",
            project_id=str(project_id),
            error=str(e),
            exc_info=True
        )
    finally:
        # Remove connection from tracking
        async with connection_lock:
            if project_id in project_connections:
                project_connections[project_id].discard(websocket)
                if not project_connections[project_id]:
                    del project_connections[project_id]
        
        logger.info(
            "WebSocket connection cleaned up",
            project_id=str(project_id),
            remaining_connections=len(project_connections.get(project_id, set()))
        )


async def handle_client_message(
    websocket: WebSocket,
    project_id: UUID,
    data: Dict,
    db: Session
):
    """Handle messages from the client."""
    
    message_type = data.get("type")
    world_service = ProjectWorldService()
    
    if message_type == "request_state":
        # Send current world state
        state = world_service.get_project_world_state(project_id)
        await websocket.send_json({
            "type": "world_state",
            "data": state
        })
        
    elif message_type == "request_metrics":
        # Send detailed metrics
        state = world_service.get_project_world_state(project_id)
        if state:
            await websocket.send_json({
                "type": "metrics",
                "data": {
                    "simulation": {
                        "time": state.get("simulation_time", 0),
                        "frames": state.get("frame_count", 0),
                        "fps": state.get("config", {}).get("target_fps", 30)
                    },
                    "agents": state.get("agent_count", 0),
                    "tasks": state.get("task_stats", {}),
                    "performance": state.get("metrics", {})
                }
            })
    
    elif message_type == "control":
        # Handle simulation control commands
        command = data.get("command")
        success = False
        
        if command == "start":
            success = await world_service.start_project_world(db, project_id)
        elif command == "stop":
            success = await world_service.stop_project_world(db, project_id)
        elif command == "pause":
            success = await world_service.pause_project_world(db, project_id)
        elif command == "resume":
            success = await world_service.resume_project_world(db, project_id)
        
        await websocket.send_json({
            "type": "control_response",
            "command": command,
            "success": success
        })
        
        # Send updated state after control command
        if success:
            state = world_service.get_project_world_state(project_id)
            await websocket.send_json({
                "type": "world_state",
                "data": state
            })
    
    else:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown message type: {message_type}"
        })


async def broadcast_world_event(project_id: UUID, event_type: str, event_data: Dict):
    """Broadcast an event to all connected clients for a project."""
    
    if project_id not in project_connections:
        return
    
    message = {
        "type": "world_event",
        "event_type": event_type,
        "data": event_data
    }
    
    # Send to all connected clients
    disconnected = []
    for websocket in project_connections[project_id]:
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.warning(
                "Failed to send to websocket",
                project_id=str(project_id),
                error=str(e)
            )
            disconnected.append(websocket)
    
    # Clean up disconnected websockets
    if disconnected:
        async with connection_lock:
            for ws in disconnected:
                project_connections[project_id].discard(ws)