"""Service layer for project world management."""

import asyncio
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models.project import Project, ProjectStatus
from models.agent import Agent
from models.workspace import Workspace
from models.agent_task import AgentTask
from finalboss.projects.manager import ProjectWorldManager
from finalboss.core.entity import Entity

import structlog

logger = structlog.get_logger(__name__)


class ProjectWorldService:
    """Service for managing project ECS worlds."""
    
    _instance: Optional['ProjectWorldService'] = None
    _manager: Optional[ProjectWorldManager] = None
    
    def __new__(cls):
        """Singleton pattern for project world service."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._manager = ProjectWorldManager()
        return cls._instance
    
    @property
    def manager(self) -> ProjectWorldManager:
        """Get the project world manager."""
        return self._manager
    
    async def initialize_project_world(
        self,
        db: Session,
        project_id: UUID,
        auto_start: bool = False
    ) -> bool:
        """Initialize an ECS world for a project."""
        
        # Get project from database
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            logger.error("Project not found", project_id=str(project_id))
            return False
        
        # Check if world already exists
        existing_state = self.manager.get_project_state(project_id)
        if existing_state:
            logger.info("Project world already exists", project_id=str(project_id))
            return True
        
        # Get project workspace if it exists
        workspace = db.query(Workspace).filter(
            Workspace.project_id == project_id
        ).first()
        
        workspace_id = workspace.id if workspace else None
        workspace_root = workspace.root_path if workspace else None
        
        # Prepare configuration
        config = {
            "target_fps": 30.0,
            "environment_variables": project.environment_variables or {},
            "features": {},
            "enabled_tools": []
        }
        
        if project.config:
            config.update(project.config)
        
        # Create the world
        try:
            world = await self.manager.create_project_world(
                project_id=project_id,
                project_name=project.name,
                project_type=project.project_type.value,
                workspace_id=workspace_id,
                workspace_root=workspace_root,
                config=config
            )
            
            # Update project status
            project.status = ProjectStatus.INITIALIZING
            db.commit()
            
            # Start world if requested
            if auto_start or project.auto_start:
                await self.start_project_world(db, project_id)
            else:
                project.status = ProjectStatus.ACTIVE
                db.commit()
            
            logger.info(
                "Project world initialized",
                project_id=str(project_id),
                project_name=project.name,
                auto_start=auto_start
            )
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to initialize project world",
                project_id=str(project_id),
                error=str(e),
                exc_info=True
            )
            
            project.status = ProjectStatus.ERROR
            db.commit()
            
            return False
    
    async def start_project_world(self, db: Session, project_id: UUID) -> bool:
        """Start a project's ECS world simulation."""
        
        # Ensure world is initialized
        if not self.manager.get_project_state(project_id):
            if not await self.initialize_project_world(db, project_id):
                return False
        
        # Start the world
        success = await self.manager.start_project_world(project_id)
        
        if success:
            # Update project status
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = ProjectStatus.ACTIVE
                project.last_activity_at = datetime.utcnow()
                db.commit()
        
        return success
    
    async def stop_project_world(self, db: Session, project_id: UUID) -> bool:
        """Stop a project's ECS world simulation."""
        
        success = await self.manager.stop_project_world(project_id)
        
        if success:
            # Update project status
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = ProjectStatus.STOPPED
                db.commit()
        
        return success
    
    async def pause_project_world(self, db: Session, project_id: UUID) -> bool:
        """Pause a project's ECS world simulation."""
        
        success = await self.manager.pause_project_world(project_id)
        
        if success:
            # Update project status
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = ProjectStatus.PAUSED
                db.commit()
        
        return success
    
    async def resume_project_world(self, db: Session, project_id: UUID) -> bool:
        """Resume a paused project's ECS world simulation."""
        
        success = await self.manager.resume_project_world(project_id)
        
        if success:
            # Update project status
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = ProjectStatus.ACTIVE
                project.last_activity_at = datetime.utcnow()
                db.commit()
        
        return success
    
    def get_project_filesystem_resources(self, project_id: UUID) -> List[Dict[str, Any]]:
        """Get filesystem resources from a project's ECS world."""
        return self.manager.get_project_filesystem_resources(project_id)
    
    async def add_agent_to_project_world(
        self,
        db: Session,
        project_id: UUID,
        agent_id: UUID
    ) -> bool:
        """Add an existing agent to a project's ECS world."""
        
        # Get agent from database
        agent = db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            logger.error("Agent not found", agent_id=str(agent_id))
            return False
        
        # Ensure world is initialized
        if not self.manager.get_project_state(project_id):
            if not await self.initialize_project_world(db, project_id):
                return False
        
        # Add agent to world
        agent_data = {
            "name": agent.name,
            "type": agent.agent_type.value,
            "capabilities": []  # Could be extended with actual capabilities
        }
        
        entity = self.manager.add_agent_to_project(project_id, agent_data)
        
        if entity:
            # Update agent status
            from models.agent import AgentStatus
            agent.status = AgentStatus.ACTIVE
            agent.last_activity_at = datetime.utcnow()
            db.commit()
            
            logger.info(
                "Agent added to project world",
                project_id=str(project_id),
                agent_id=str(agent_id),
                entity_id=str(entity.id)
            )
            
            return True
        
        return False
    
    async def create_task_in_project_world(
        self,
        db: Session,
        project_id: UUID,
        task_id: UUID
    ) -> bool:
        """Create a task in a project's ECS world."""
        
        # Get task from database
        task = db.query(AgentTask).filter(AgentTask.id == task_id).first()
        if not task:
            logger.error("Task not found", task_id=str(task_id))
            return False
        
        # Ensure world is initialized
        if not self.manager.get_project_state(project_id):
            if not await self.initialize_project_world(db, project_id):
                return False
        
        # Create task in world
        task_data = {
            "name": task.name,
            "description": task.description,
            "priority": task.priority,
            "assigned_to": task.agent_id,
            "dependencies": []  # Could be extended with actual dependencies
        }
        
        entity = self.manager.create_task_in_project(project_id, task_data)
        
        if entity:
            logger.info(
                "Task created in project world",
                project_id=str(project_id),
                task_id=str(task_id),
                entity_id=str(entity.id)
            )
            
            return True
        
        return False
    
    def get_project_world_state(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """Get the current state of a project's ECS world."""
        return self.manager.get_project_state(project_id)
    
    def get_all_project_world_states(self) -> Dict[UUID, Dict[str, Any]]:
        """Get the state of all project ECS worlds."""
        return self.manager.get_all_project_states()
    
    async def sync_project_with_database(
        self,
        db: Session,
        project_id: UUID
    ) -> bool:
        """Sync project world state with database."""
        
        state = self.get_project_world_state(project_id)
        if not state:
            return False
        
        # Update project in database
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return False
        
        # Update agent count
        project.agent_count = state.get("agent_count", 0)
        
        # Update request metrics
        metrics = state.get("metrics", {})
        project.total_requests = metrics.get("total_requests", 0)
        project.average_response_time_ms = int(metrics.get("average_response_time_ms", 0))
        
        # Update status based on world status
        world_status = state.get("world_status", "stopped")
        if world_status == "running":
            project.status = ProjectStatus.ACTIVE
        elif world_status == "paused":
            project.status = ProjectStatus.PAUSED
        elif world_status == "error":
            project.status = ProjectStatus.ERROR
        elif world_status == "stopped":
            project.status = ProjectStatus.STOPPED
        
        project.last_activity_at = datetime.utcnow()
        
        try:
            db.commit()
            return True
        except Exception as e:
            logger.error(
                "Failed to sync project with database",
                project_id=str(project_id),
                error=str(e)
            )
            db.rollback()
            return False
    
    async def cleanup_project_world(
        self,
        db: Session,
        project_id: UUID
    ) -> bool:
        """Clean up a project's ECS world."""
        
        success = await self.manager.cleanup_project_world(project_id)
        
        if success:
            # Update project status
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = ProjectStatus.ARCHIVED
                db.commit()
        
        return success
    
    async def handle_project_deletion(
        self,
        db: Session,
        project_id: UUID
    ) -> bool:
        """Handle project deletion by cleaning up its ECS world."""
        
        # Stop and cleanup world
        await self.stop_project_world(db, project_id)
        return await self.cleanup_project_world(db, project_id)