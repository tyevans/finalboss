"""Systems for project management and coordination."""

import asyncio
import time
from typing import List, Dict, Any, Optional
from uuid import UUID
import structlog

from ..core.system import System
from ..core.entity import EntityManager
from ..core.component import ComponentManager
from .components import ProjectWorldComponent, ProjectConfigComponent, ProjectMetricsComponent
from ..components.identity import IdentityComponent
from ..components.task import TaskComponent
from ..ai.components.cognitive import AIComponent

logger = structlog.get_logger(__name__)


class ProjectSystem(System):
    """System for managing project-level operations and coordination."""
    
    def __init__(self, priority: int = 20):
        super().__init__(priority)
        self.requires(ProjectWorldComponent)
        self._last_metrics_update = time.time()
        self._metrics_update_interval = 5.0  # Update metrics every 5 seconds
    
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process project-related updates."""
        
        # Get all project entities
        project_entities = self.get_matching_entities(entity_manager)
        
        for project_entity in project_entities:
            project_world = component_manager.get_component(
                project_entity.id, ProjectWorldComponent
            )
            
            if not project_world:
                continue
            
            # Update simulation time and frame count
            project_world.simulation_time += delta_time
            project_world.frame_count += 1
            
            # Process based on project status
            if project_world.world_status == "running":
                await self._process_running_project(
                    project_entity, project_world,
                    entity_manager, component_manager, delta_time
                )
            
            # Update metrics periodically
            current_time = time.time()
            if current_time - self._last_metrics_update >= self._metrics_update_interval:
                await self._update_project_metrics(
                    project_entity, project_world,
                    entity_manager, component_manager
                )
                self._last_metrics_update = current_time
    
    async def _process_running_project(
        self,
        project_entity,
        project_world: ProjectWorldComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process a running project."""
        
        # Check agent health
        await self._check_agent_health(
            project_world, entity_manager, component_manager
        )
        
        # Process active tasks
        await self._process_active_tasks(
            project_world, entity_manager, component_manager, delta_time
        )
        
        # Apply resource limits if configured
        config = component_manager.get_component(
            project_entity.id, ProjectConfigComponent
        )
        if config:
            await self._enforce_resource_limits(project_world, config)
    
    async def _check_agent_health(
        self,
        project_world: ProjectWorldComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager
    ) -> None:
        """Check health of agents in the project."""
        
        # Clean up destroyed agents
        active_agents = set()
        for agent_id in project_world.agent_entities:
            agent_entity = entity_manager.get_entity(agent_id)
            if agent_entity and agent_entity.active:
                active_agents.add(agent_id)
            else:
                logger.info(
                    "Removing inactive agent from project",
                    agent_id=str(agent_id),
                    project_id=str(project_world.project_id)
                )
        
        project_world.agent_entities = active_agents
    
    async def _process_active_tasks(
        self,
        project_world: ProjectWorldComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process active tasks in the project."""
        
        completed_tasks = []
        
        for task_id in project_world.active_tasks:
            task_entity = entity_manager.get_entity(task_id)
            if not task_entity:
                completed_tasks.append(task_id)
                continue
            
            task_comp = component_manager.get_component(task_entity.id, TaskComponent)
            if not task_comp:
                continue
            
            # Update task elapsed time
            task_comp.elapsed_time += delta_time
            
            # Check if task is completed
            if task_comp.status == "completed":
                completed_tasks.append(task_id)
                logger.info(
                    "Task completed",
                    task_id=str(task_id),
                    task_name=task_comp.name,
                    project_id=str(project_world.project_id),
                    elapsed_time=task_comp.elapsed_time
                )
            
            # Check for task timeout
            elif task_comp.timeout and task_comp.elapsed_time > task_comp.timeout:
                task_comp.status = "timeout"
                completed_tasks.append(task_id)
                logger.warning(
                    "Task timed out",
                    task_id=str(task_id),
                    task_name=task_comp.name,
                    timeout=task_comp.timeout
                )
        
        # Move completed tasks
        for task_id in completed_tasks:
            project_world.complete_task(task_id)
    
    async def _enforce_resource_limits(
        self,
        project_world: ProjectWorldComponent,
        config: ProjectConfigComponent
    ) -> None:
        """Enforce resource limits for the project."""
        
        # Check agent limit
        if len(project_world.agent_entities) > project_world.max_agents:
            logger.warning(
                "Project exceeds max agents",
                project_id=str(project_world.project_id),
                current_agents=len(project_world.agent_entities),
                max_agents=project_world.max_agents
            )
            # Could implement agent removal logic here
    
    async def _update_project_metrics(
        self,
        project_entity,
        project_world: ProjectWorldComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager
    ) -> None:
        """Update project metrics."""
        
        metrics = component_manager.get_component(
            project_entity.id, ProjectMetricsComponent
        )
        
        if not metrics:
            return
        
        # Update uptime
        if project_world.world_status == "running":
            metrics.uptime_seconds += self._metrics_update_interval
        else:
            metrics.downtime_seconds += self._metrics_update_interval
        
        # Calculate availability
        total_time = metrics.uptime_seconds + metrics.downtime_seconds
        if total_time > 0:
            metrics.availability_percent = (metrics.uptime_seconds / total_time) * 100
        
        # Update active agent count
        metrics.active_agents = len(project_world.agent_entities)
        
        # Count agent errors
        for agent_id in project_world.agent_entities:
            agent_entity = entity_manager.get_entity(agent_id)
            if agent_entity:
                ai_comp = component_manager.get_component(agent_entity.id, AIComponent)
                if ai_comp and ai_comp.state == "error":
                    metrics.agent_errors += 1


class ProjectCoordinationSystem(System):
    """System for coordinating cross-project operations."""
    
    def __init__(self, priority: int = 25):
        super().__init__(priority)
        self.requires(ProjectWorldComponent)
        self._coordination_rules: List[Dict[str, Any]] = []
    
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process cross-project coordination."""
        
        # Get all project entities
        project_entities = self.get_matching_entities(entity_manager)
        
        if len(project_entities) < 2:
            return  # No coordination needed with single project
        
        # Build project map
        projects = {}
        for entity in project_entities:
            project_world = component_manager.get_component(
                entity.id, ProjectWorldComponent
            )
            if project_world:
                projects[project_world.project_id] = {
                    "entity": entity,
                    "world": project_world,
                    "config": component_manager.get_component(
                        entity.id, ProjectConfigComponent
                    )
                }
        
        # Apply coordination rules
        for rule in self._coordination_rules:
            await self._apply_coordination_rule(rule, projects, component_manager)
    
    async def _apply_coordination_rule(
        self,
        rule: Dict[str, Any],
        projects: Dict[UUID, Dict[str, Any]],
        component_manager: ComponentManager
    ) -> None:
        """Apply a coordination rule between projects."""
        
        rule_type = rule.get("type")
        
        if rule_type == "resource_sharing":
            await self._coordinate_resource_sharing(rule, projects)
        elif rule_type == "task_delegation":
            await self._coordinate_task_delegation(rule, projects, component_manager)
        elif rule_type == "agent_migration":
            await self._coordinate_agent_migration(rule, projects)
    
    async def _coordinate_resource_sharing(
        self,
        rule: Dict[str, Any],
        projects: Dict[UUID, Dict[str, Any]]
    ) -> None:
        """Coordinate resource sharing between projects."""
        
        # Calculate total resource usage
        total_memory = 0
        total_cpu = 0
        
        for project_data in projects.values():
            config = project_data.get("config")
            if config:
                total_memory += config.max_memory_mb
                total_cpu += config.max_cpu_cores
        
        # Check if rebalancing is needed
        max_total_memory = rule.get("max_total_memory_mb", 16384)
        max_total_cpu = rule.get("max_total_cpu_cores", 8)
        
        if total_memory > max_total_memory or total_cpu > max_total_cpu:
            logger.warning(
                "Resource limits exceeded across projects",
                total_memory=total_memory,
                max_memory=max_total_memory,
                total_cpu=total_cpu,
                max_cpu=max_total_cpu
            )
            # Could implement resource rebalancing logic here
    
    async def _coordinate_task_delegation(
        self,
        rule: Dict[str, Any],
        projects: Dict[UUID, Dict[str, Any]],
        component_manager: ComponentManager
    ) -> None:
        """Coordinate task delegation between projects."""
        
        # Find projects with task overflow
        for source_project_id, source_data in projects.items():
            source_world = source_data["world"]
            
            # Check if project has too many tasks
            if len(source_world.active_tasks) > rule.get("max_tasks_per_project", 50):
                # Find target project with capacity
                for target_project_id, target_data in projects.items():
                    if target_project_id == source_project_id:
                        continue
                    
                    target_world = target_data["world"]
                    if len(target_world.active_tasks) < rule.get("min_tasks_for_delegation", 10):
                        # Could implement task migration logic here
                        logger.info(
                            "Task delegation opportunity detected",
                            source_project=str(source_project_id),
                            target_project=str(target_project_id),
                            source_tasks=len(source_world.active_tasks),
                            target_tasks=len(target_world.active_tasks)
                        )
                        break
    
    async def _coordinate_agent_migration(
        self,
        rule: Dict[str, Any],
        projects: Dict[UUID, Dict[str, Any]]
    ) -> None:
        """Coordinate agent migration between projects."""
        
        # Find projects that need rebalancing
        for source_project_id, source_data in projects.items():
            source_world = source_data["world"]
            
            # Check if project has too many agents
            if len(source_world.agent_entities) >= source_world.max_agents:
                # Find target project with capacity
                for target_project_id, target_data in projects.items():
                    if target_project_id == source_project_id:
                        continue
                    
                    target_world = target_data["world"]
                    if len(target_world.agent_entities) < target_world.max_agents * 0.5:
                        # Could implement agent migration logic here
                        logger.info(
                            "Agent migration opportunity detected",
                            source_project=str(source_project_id),
                            target_project=str(target_project_id),
                            source_agents=len(source_world.agent_entities),
                            target_agents=len(target_world.agent_entities)
                        )
                        break
    
    def add_coordination_rule(self, rule: Dict[str, Any]) -> None:
        """Add a coordination rule."""
        self._coordination_rules.append(rule)
    
    def remove_coordination_rule(self, rule_id: str) -> None:
        """Remove a coordination rule by ID."""
        self._coordination_rules = [
            r for r in self._coordination_rules
            if r.get("id") != rule_id
        ]