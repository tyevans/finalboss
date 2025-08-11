"""Project world manager for orchestrating project-specific ECS worlds."""

import asyncio
import time
from typing import Dict, Optional, List, Any, Set, Callable
from uuid import UUID
from datetime import datetime
import structlog

from ..core.world import World
from ..core.entity import Entity
from ..systems.filesystem import FileSystemManager
from ..systems.lifecycle import LifecycleSystem
from ..ai.systems import AISystem
from ..ai.task_system import TaskExecutionSystem
from ..orchestration.orchestrator import AgentOrchestrator
from ..orchestration.agent_factory import AgentFactory
from .components import ProjectWorldComponent, ProjectConfigComponent, ProjectMetricsComponent
from ..components.filesystem import WorkspaceComponent
from ..components.task import TaskComponent
from ..components.identity import IdentityComponent

logger = structlog.get_logger(__name__)


class ProjectWorldManager:
    """Manages individual ECS worlds for projects."""
    
    def __init__(self):
        # Map project IDs to their worlds
        self._project_worlds: Dict[UUID, World] = {}
        self._project_entities: Dict[UUID, Entity] = {}
        self._world_tasks: Dict[UUID, asyncio.Task] = {}
        self._orchestrators: Dict[UUID, AgentOrchestrator] = {}
        
        # Event listeners for broadcasting world events
        self._event_listeners: Dict[UUID, List[Callable]] = {}
        
    async def create_project_world(
        self,
        project_id: UUID,
        project_name: str,
        project_type: str = "custom",
        workspace_id: Optional[UUID] = None,
        workspace_root: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> World:
        """Create a new ECS world for a project."""
        
        # Create the world with project-specific FPS
        target_fps = config.get("target_fps", 30.0) if config else 30.0
        world = World(target_fps=target_fps)
        
        # Initialize core systems
        await self._initialize_project_systems(world, project_type)
        
        # Create project entity with components
        project_entity = world.entity_manager.create_entity()
        
        # Add project world component
        project_world = ProjectWorldComponent(
            project_id=project_id,
            project_name=project_name,
            project_type=project_type,
            workspace_id=workspace_id,
            workspace_root=workspace_root,
            target_fps=target_fps
        )
        world.add_component(project_entity, project_world)
        
        # Add project config component
        project_config = ProjectConfigComponent()
        if config:
            project_config.environment_variables = config.get("environment_variables", {})
            project_config.features = config.get("features", {})
            project_config.enabled_tools = set(config.get("enabled_tools", []))
        world.add_component(project_entity, project_config)
        
        # Add metrics component
        metrics = ProjectMetricsComponent()
        world.add_component(project_entity, metrics)
        
        # Initialize workspace if provided
        if workspace_id and workspace_root:
            await self._initialize_workspace(world, workspace_id, workspace_root)
        
        # Create orchestrator for the world
        orchestrator = AgentOrchestrator(world)
        self._orchestrators[project_id] = orchestrator
        
        # Store references
        self._project_worlds[project_id] = world
        self._project_entities[project_id] = project_entity
        
        logger.info(
            "Project world created",
            project_id=str(project_id),
            project_name=project_name,
            project_type=project_type,
            target_fps=target_fps
        )
        
        return world
    
    async def _initialize_project_systems(self, world: World, project_type: str) -> None:
        """Initialize systems based on project type."""
        
        # Add core systems that all projects need
        world.add_system(LifecycleSystem(priority=10))
        world.add_system(FileSystemManager(world))
        
        # Add AI system for agent projects
        if project_type in ["chat_bot", "task_executor", "workflow", "custom"]:
            world.add_system(AISystem(priority=50))
            world.add_system(TaskExecutionSystem(priority=60))
        
        # Initialize all systems
        await world.initialize()
    
    async def _initialize_workspace(self, world: World, workspace_id: UUID, workspace_root: str) -> Optional[Entity]:
        """Initialize file workspace for the project."""
        file_system = None
        for system in world.system_manager.get_all_systems():
            if isinstance(system, FileSystemManager):
                file_system = system
                break
        
        if file_system:
            # Create workspace entity
            workspace_entity = file_system.create_workspace(
                name=f"Project Workspace {workspace_id}",
                root_path=workspace_root,
                description="Project file workspace"
            )
            
            # Store workspace reference in project world component
            for project_id, project_entity in self._project_entities.items():
                if world.has_component(project_entity, ProjectWorldComponent):
                    project_world = world.get_component(project_entity, ProjectWorldComponent)
                    if project_world.workspace_id == workspace_id:
                        project_world.workspace_entity_id = workspace_entity.id
                        break
            
            # Scan workspace
            try:
                scan_results = await asyncio.wait_for(
                    asyncio.to_thread(file_system.scan_workspace, workspace_entity),
                    timeout=30.0
                )
                logger.info(
                    "Workspace scan completed",
                    workspace_id=str(workspace_id),
                    files_discovered=scan_results.get("files_discovered", 0),
                    directories_discovered=scan_results.get("directories_discovered", 0)
                )
                return workspace_entity
            except asyncio.TimeoutError:
                logger.warning("Workspace scan timed out", workspace_id=str(workspace_id))
                return workspace_entity
        
        return None
    
    async def start_project_world(self, project_id: UUID) -> bool:
        """Start running a project's world simulation."""
        world = self._project_worlds.get(project_id)
        if not world:
            logger.error("Project world not found", project_id=str(project_id))
            return False
        
        # Get project component and update status
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                project_world.world_status = "running"
        
        # Create and start the world simulation task
        task = asyncio.create_task(self._run_world_simulation(project_id, world))
        self._world_tasks[project_id] = task
        
        logger.info("Project world started", project_id=str(project_id))
        return True
    
    async def _run_world_simulation(self, project_id: UUID, world: World) -> None:
        """Run the world simulation loop for a project."""
        try:
            # Emit simulation started event
            await self._emit_event(project_id, "simulation_started", {
                "project_id": str(project_id),
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Run simulation with periodic event emission
            last_event_time = time.time()
            event_interval = 1.0  # Emit events every second
            
            while world.running:
                await world.step()
                
                # Emit periodic update events
                current_time = time.time()
                if current_time - last_event_time >= event_interval:
                    state = self.get_project_state(project_id)
                    if state:
                        await self._emit_event(project_id, "simulation_update", state)
                    last_event_time = current_time
                    
        except Exception as e:
            logger.error(
                "World simulation error",
                project_id=str(project_id),
                error=str(e),
                exc_info=True
            )
            
            # Update project status to error
            project_entity = self._project_entities.get(project_id)
            if project_entity:
                project_world = world.get_component(project_entity, ProjectWorldComponent)
                if project_world:
                    project_world.world_status = "error"
            
            # Emit error event
            await self._emit_event(project_id, "simulation_error", {
                "project_id": str(project_id),
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            })
        finally:
            # Emit simulation stopped event
            await self._emit_event(project_id, "simulation_stopped", {
                "project_id": str(project_id),
                "timestamp": datetime.utcnow().isoformat()
            })
    
    async def stop_project_world(self, project_id: UUID) -> bool:
        """Stop a project's world simulation."""
        world = self._project_worlds.get(project_id)
        if not world:
            return False
        
        # Stop the world
        await world.stop()
        
        # Cancel the simulation task
        task = self._world_tasks.get(project_id)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Update project status
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                project_world.world_status = "stopped"
        
        logger.info("Project world stopped", project_id=str(project_id))
        return True
    
    async def pause_project_world(self, project_id: UUID) -> bool:
        """Pause a project's world simulation."""
        world = self._project_worlds.get(project_id)
        if not world:
            return False
        
        world.pause()
        
        # Update project status
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                project_world.world_status = "paused"
        
        logger.info("Project world paused", project_id=str(project_id))
        return True
    
    async def resume_project_world(self, project_id: UUID) -> bool:
        """Resume a paused project's world simulation."""
        world = self._project_worlds.get(project_id)
        if not world:
            return False
        
        world.resume()
        
        # Update project status
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                project_world.world_status = "running"
        
        logger.info("Project world resumed", project_id=str(project_id))
        return True
    
    def add_agent_to_project(
        self,
        project_id: UUID,
        agent_data: Dict[str, Any]
    ) -> Optional[Entity]:
        """Add an agent to a project world."""
        world = self._project_worlds.get(project_id)
        orchestrator = self._orchestrators.get(project_id)
        
        if not world or not orchestrator:
            logger.error("Project world or orchestrator not found", project_id=str(project_id))
            return None
        
        # Use agent factory to create agent
        agent_entity = orchestrator.agent_factory.create_agent(
            name=agent_data.get("name", "Agent"),
            agent_type=agent_data.get("type", "generic"),
            capabilities=agent_data.get("capabilities", [])
        )
        
        # Update project component
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                if not project_world.add_agent(agent_entity.id):
                    logger.warning(
                        "Max agents reached for project",
                        project_id=str(project_id),
                        max_agents=project_world.max_agents
                    )
                    world.entity_manager.destroy_entity(agent_entity)
                    return None
                
                # Update metrics
                metrics = world.get_component(project_entity, ProjectMetricsComponent)
                if metrics:
                    metrics.total_agents_created += 1
                    metrics.active_agents = project_world.get_agent_count()
        
        logger.info(
            "Agent added to project",
            project_id=str(project_id),
            agent_id=str(agent_entity.id),
            agent_name=agent_data.get("name")
        )
        
        return agent_entity
    
    def create_task_in_project(
        self,
        project_id: UUID,
        task_data: Dict[str, Any]
    ) -> Optional[Entity]:
        """Create a task in a project world."""
        world = self._project_worlds.get(project_id)
        if not world:
            return None
        
        # Create task entity
        task_entity = world.entity_manager.create_entity()
        
        # Add task component
        task = TaskComponent(
            name=task_data.get("name", "Task"),
            description=task_data.get("description", ""),
            priority=task_data.get("priority", 0),
            assigned_to=task_data.get("assigned_to"),
            dependencies=set(task_data.get("dependencies", []))
        )
        world.add_component(task_entity, task)
        
        # Update project component
        project_entity = self._project_entities.get(project_id)
        if project_entity:
            project_world = world.get_component(project_entity, ProjectWorldComponent)
            if project_world:
                project_world.add_task(task_entity.id)
            
            # Update metrics
            metrics = world.get_component(project_entity, ProjectMetricsComponent)
            if metrics:
                metrics.tasks_created += 1
        
        logger.info(
            "Task created in project",
            project_id=str(project_id),
            task_id=str(task_entity.id),
            task_name=task_data.get("name")
        )
        
        return task_entity
    
    def get_project_state(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """Get the current state of a project world."""
        world = self._project_worlds.get(project_id)
        project_entity = self._project_entities.get(project_id)
        
        if not world or not project_entity:
            return None
        
        # Get components
        project_world = world.get_component(project_entity, ProjectWorldComponent)
        project_config = world.get_component(project_entity, ProjectConfigComponent)
        metrics = world.get_component(project_entity, ProjectMetricsComponent)
        
        if not project_world:
            return None
        
        # Collect agent information
        agents = []
        for agent_id in project_world.agent_entities:
            agent_entity = world.entity_manager.get_entity(agent_id)
            if agent_entity:
                identity = world.get_component(agent_entity, IdentityComponent)
                if identity:
                    agents.append({
                        "id": str(agent_id),
                        "name": identity.name,
                        "type": identity.agent_type,
                        "active": agent_entity.active
                    })
        
        # Collect task information
        tasks = []
        for task_id in project_world.active_tasks:
            task_entity = world.entity_manager.get_entity(task_id)
            if task_entity:
                task_comp = world.get_component(task_entity, TaskComponent)
                if task_comp:
                    tasks.append({
                        "id": str(task_id),
                        "name": task_comp.name,
                        "status": task_comp.status,
                        "priority": task_comp.priority
                    })
        
        return {
            "project_id": str(project_id),
            "project_name": project_world.project_name,
            "world_status": project_world.world_status,
            "simulation_time": project_world.simulation_time,
            "frame_count": project_world.frame_count,
            "agents": agents,
            "agent_count": len(agents),
            "tasks": tasks,
            "task_stats": project_world.get_task_stats(),
            "config": {
                "target_fps": project_world.target_fps,
                "deployment_environment": project_config.deployment_environment if project_config else "development",
                "features": project_config.features if project_config else {}
            },
            "metrics": {
                "total_requests": metrics.total_requests if metrics else 0,
                "success_rate": metrics.get_success_rate() if metrics else 0.0,
                "average_response_time_ms": metrics.average_response_time_ms if metrics else 0.0,
                "uptime_seconds": metrics.uptime_seconds if metrics else 0.0
            }
        }
    
    def get_all_project_states(self) -> Dict[UUID, Dict[str, Any]]:
        """Get the state of all project worlds."""
        states = {}
        for project_id in self._project_worlds:
            state = self.get_project_state(project_id)
            if state:
                states[project_id] = state
        return states
    
    def get_project_filesystem_resources(self, project_id: UUID) -> List[Dict[str, Any]]:
        """Get filesystem resources (files and directories) from a project world."""
        world = self._project_worlds.get(project_id)
        project_entity = self._project_entities.get(project_id)
        
        if not world or not project_entity:
            return []
        
        # Get project world component to find workspace
        project_world = world.get_component(project_entity, ProjectWorldComponent)
        if not project_world or not hasattr(project_world, 'workspace_entity_id'):
            return []
        
        # Get workspace entity
        workspace_entity = world.entity_manager.get_entity(project_world.workspace_entity_id) if hasattr(project_world, 'workspace_entity_id') else None
        if not workspace_entity:
            # Try to find workspace by workspace_id
            from ..components.filesystem import WorkspaceComponent, FileInodeComponent, FileContentComponent
            for entity in world.entity_manager.get_all_entities():
                workspace_comp = world.get_component(entity, WorkspaceComponent)
                if workspace_comp and workspace_comp.workspace_id == project_world.workspace_id:
                    workspace_entity = entity
                    break
        
        if not workspace_entity:
            return []
        
        # Collect all file entities in this workspace
        resources = []
        from ..components.filesystem import FileInodeComponent, FileContentComponent
        
        for entity in world.entity_manager.get_all_entities():
            inode = world.get_component(entity, FileInodeComponent)
            if inode and inode.workspace_id == project_world.workspace_id:
                resource = {
                    "id": str(inode.inode_id),
                    "name": inode.name,
                    "path": inode.path,
                    "parent_path": inode.parent_path,
                    "is_directory": inode.is_directory,
                    "size": inode.size,
                    "mime_type": inode.mime_type,
                    "modified_at": inode.modified_at.isoformat() if inode.modified_at else None,
                    "extension": inode.get_extension()
                }
                
                # Add content metadata if available
                content = world.get_component(entity, FileContentComponent)
                if content:
                    resource["line_count"] = content.line_count
                    resource["language"] = content.language
                    resource["is_binary"] = content.is_binary
                
                resources.append(resource)
        
        # Sort by path for better organization
        resources.sort(key=lambda x: x["path"])
        
        return resources
    
    async def cleanup_project_world(self, project_id: UUID) -> bool:
        """Clean up and remove a project world."""
        # Stop the world first
        await self.stop_project_world(project_id)
        
        # Remove from tracking
        self._project_worlds.pop(project_id, None)
        self._project_entities.pop(project_id, None)
        self._world_tasks.pop(project_id, None)
        self._orchestrators.pop(project_id, None)
        self._event_listeners.pop(project_id, None)
        
        logger.info("Project world cleaned up", project_id=str(project_id))
        return True
    
    def register_event_listener(self, project_id: UUID, listener: Callable) -> None:
        """Register an event listener for a project."""
        if project_id not in self._event_listeners:
            self._event_listeners[project_id] = []
        self._event_listeners[project_id].append(listener)
        logger.debug("Event listener registered", project_id=str(project_id))
    
    def unregister_event_listener(self, project_id: UUID, listener: Callable) -> None:
        """Unregister an event listener for a project."""
        if project_id in self._event_listeners:
            try:
                self._event_listeners[project_id].remove(listener)
                logger.debug("Event listener unregistered", project_id=str(project_id))
            except ValueError:
                pass
    
    async def _emit_event(self, project_id: UUID, event_type: str, event_data: Dict[str, Any]) -> None:
        """Emit an event to all registered listeners."""
        if project_id not in self._event_listeners:
            return
        
        for listener in self._event_listeners[project_id]:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(event_type, event_data)
                else:
                    listener(event_type, event_data)
            except Exception as e:
                logger.error(
                    "Error in event listener",
                    project_id=str(project_id),
                    event_type=event_type,
                    error=str(e)
                )