"""ECS-based agent management service that bridges database and ECS world."""

import asyncio
from typing import Dict, List, Optional, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session

from models.agent import Agent, AgentStatus, AgentType
from models.agent_query import AgentQuery
from models.agent_chat_session import AgentChatSession, AgentChatMessage
from models.tool import Tool
from models.agent_tool import AgentTool
from schemas.agent import AgentCreate, AgentUpdate, AgentResponse
from schemas.agent_query import QueryRequest, QueryResponse

from finalboss.core import World, Entity
from finalboss.orchestration.orchestrator import AgentOrchestrator
from finalboss.orchestration.agent_factory import AgentFactory
from finalboss.ai.components import (
    AIComponent, GoalComponent, MemoryComponent
)
from finalboss.components.identity import IdentityComponent
from finalboss.components.message import MessageComponent
from finalboss.components.task import TaskComponent
from finalboss.mcp.components import MCPClientComponent
from finalboss.ai.systems import AISystem
from finalboss.ai.task_system import TaskExecutionSystem
from finalboss.mcp import MCPToolSystem
from finalboss.builtin_tools.task_delegation import TASK_TOOLS

import logging
logger = logging.getLogger(__name__)


class ECSAgentService:
    """Service that manages agents using the ECS architecture."""
    
    _instance = None
    _world = None
    _orchestrator = None
    _world_task = None  # Track the simulation task
    _simulation_running = False  # Track if simulation is running
    
    def __init__(self, db: Session):
        self.db = db
        self.entity_map: Dict[UUID, Entity] = {}  # agent_id -> entity
        self.agent_map: Dict[UUID, Agent] = {}    # entity_id -> agent model
        
        # Initialize ECS world if not already done
        if not ECSAgentService._world:
            ECSAgentService._world = World(target_fps=10)  # 10 updates per second
            ECSAgentService._orchestrator = AgentOrchestrator(ECSAgentService._world)
            self._initialize_systems(ECSAgentService._world, ECSAgentService._orchestrator)
            logger.info("ECS world initialized (not running - will start on-demand)")
        
        self.world = ECSAgentService._world
        self.orchestrator = ECSAgentService._orchestrator
        self.factory = AgentFactory(self.world)
    
    @classmethod
    def get_instance(cls, db: Session = None) -> 'ECSAgentService':
        """Get singleton instance of the service."""
        if cls._instance is None:
            if db is None:
                raise ValueError("Database session required for first initialization")
            cls._instance = cls(db)
        return cls._instance
    
    def _initialize_systems(self, world: World, orchestrator: AgentOrchestrator):
        """Initialize the ECS world systems."""
        # Add core systems
        # Don't specify a global backend - let each agent use its own
        ai_system = AISystem(priority=50, backend_name=None)
        task_system = TaskExecutionSystem(priority=40, orchestrator=orchestrator)
        mcp_tool_system = MCPToolSystem(priority=30)
        
        world.add_system(ai_system)
        world.add_system(task_system)
        world.add_system(mcp_tool_system)
        
        # Link systems
        ai_system.set_tool_system(mcp_tool_system)
        task_system.set_task_service(None)  # Will be set when task service is available
        
        logger.info("ECS World initialized with AI, Task, and Tool systems")
    
    async def _run_world(self):
        """Run the world simulation loop."""
        logger.info("Starting ECS world simulation")
        ECSAgentService._simulation_running = True
        while ECSAgentService._simulation_running:
            try:
                await self.world.step()
                await asyncio.sleep(1.0 / self.world.target_fps)
            except Exception as e:
                logger.error(f"Error in world update: {e}")
                await asyncio.sleep(1.0)
        logger.info("ECS world simulation stopped")
    
    async def start_simulation(self):
        """Start the world simulation if not already running."""
        if not ECSAgentService._simulation_running and not ECSAgentService._world_task:
            ECSAgentService._world_task = asyncio.create_task(self._run_world())
            logger.info("Started ECS world simulation on demand")
            return True
        return False
    
    async def stop_simulation(self):
        """Stop the world simulation if running."""
        if ECSAgentService._simulation_running:
            ECSAgentService._simulation_running = False
            if ECSAgentService._world_task:
                await ECSAgentService._world_task
                ECSAgentService._world_task = None
            logger.info("Stopped ECS world simulation")
            return True
        return False
    
    def is_simulation_running(self) -> bool:
        """Check if the world simulation is running."""
        return ECSAgentService._simulation_running
    
    async def create_agent(
        self,
        agent_data: AgentCreate,
        organization_id: UUID
    ) -> Agent:
        """Create a new agent in both database and ECS world."""
        
        # Create database record
        db_agent = Agent(
            organization_id=organization_id,
            name=agent_data.name,
            slug=agent_data.slug,
            description=agent_data.description,
            agent_type=agent_data.agent_type,
            status=AgentStatus.INACTIVE,
            inference_backend_id=agent_data.inference_backend_id,
            config=agent_data.config or {},
            environment_variables=agent_data.environment_variables or {},
            max_memory_mb=agent_data.max_memory_mb,
            max_cpu_cores=agent_data.max_cpu_cores,
            max_concurrent_tasks=agent_data.max_concurrent_tasks,
            health_check_url=agent_data.health_check_url,
            deployment_environment=agent_data.deployment_environment,
            auto_restart=agent_data.auto_restart,
            version=agent_data.version
        )
        
        self.db.add(db_agent)
        self.db.commit()
        self.db.refresh(db_agent)
        
        # Reload with inference backend relationship
        from sqlalchemy.orm import joinedload
        db_agent = self.db.query(Agent).options(joinedload(Agent.inference_backend)).filter(Agent.id == db_agent.id).first()
        
        # Create ECS entity
        entity = await self._create_ecs_entity(db_agent)
        
        # Map agent to entity
        self.entity_map[db_agent.id] = entity
        self.agent_map[entity.id] = db_agent
        
        # Update agent status
        db_agent.status = AgentStatus.ACTIVE
        self.db.commit()
        
        logger.info(f"Created agent {db_agent.name} with entity {entity.id}")
        return db_agent
    
    async def _create_ecs_entity(self, agent: Agent) -> Entity:
        """Create an ECS entity for an agent."""
        entity = self.world.create_entity()
        
        # Add identity component
        identity = IdentityComponent(
            name=agent.name,
            agent_type=agent.agent_type.value,
            description=agent.description or f"Agent {agent.name}",
            agent_id=agent.id,
            capabilities=set(),  # Initialize empty, can be populated from config
            tags=set(),  # Initialize empty, can be populated from config
            version=agent.version,
            created_by=None,  # Not tracked in current model
            organization_id=agent.organization_id
        )
        self.world.add_component(entity, identity)
        
        # Add AI component with backend configuration
        # Extract AI config from agent.config (JSON field)
        config = agent.config or {}
        
        # Get backend type from agent's inference backend
        backend_type = None
        backend_config = {}
        if agent.inference_backend:
            backend_type = agent.inference_backend.backend_type.value
            # Store backend info for AI system to use
            backend_config = {
                "backend_id": str(agent.inference_backend.id),
                "backend_type": backend_type,
                "backend_name": agent.inference_backend.name
            }
        
        ai_component = AIComponent(
            reasoning_model=config.get("model", "gpt-4"),
            temperature=config.get("temperature", 0.7),
            max_tokens=config.get("max_tokens", 1000),
            backend_type=backend_type or "dummy",
            backend_config=backend_config,
            inference_backend_id=str(agent.inference_backend_id) if agent.inference_backend_id else None
        )
        
        self.world.add_component(entity, ai_component)
        
        # Add message component for communication
        message_component = MessageComponent()
        self.world.add_component(entity, message_component)
        
        # Add memory component
        config = agent.config or {}
        memory_component = MemoryComponent(
            short_term_capacity=config.get("memory_capacity", 50)
        )
        self.world.add_component(entity, memory_component)
        
        # Add goal component
        goal_component = GoalComponent()
        if config.get("goals"):
            for goal in config["goals"]:
                goal_component.add_goal(goal)
        self.world.add_component(entity, goal_component)
        
        # Add message component for communication
        message_component = MessageComponent()
        self.world.add_component(entity, message_component)
        
        # Add task component for task delegation
        task_component = TaskComponent(
            max_depth=config.get("max_task_depth", 5),
            allow_parallel_execution=config.get("parallel_tasks", True)
        )
        self.world.add_component(entity, task_component)
        
        # Add MCP component (always create it to support built-in tools)
        mcp_component = MCPClientComponent()
        
        # Add MCP servers if configured
        if config.get("mcp_servers"):
            for server_config in config["mcp_servers"]:
                await mcp_component.add_server(
                    server_config["name"],
                    server_config["command"],
                    server_config.get("args", []),
                    server_config.get("env", {})
                )
        
        self.world.add_component(entity, mcp_component)
        
        # Register built-in task tools
        self._register_task_tools(entity)
        
        # Register agent-assigned built-in tools
        await self._register_agent_builtin_tools(entity, agent)
        
        return entity
    
    def _register_task_tools(self, entity: Entity):
        """Register built-in task delegation tools with the agent."""
        mcp_system = self.world.get_system(MCPToolSystem)
        if mcp_system:
            for tool_class in TASK_TOOLS:
                mcp_system.register_builtin_tool(entity.id, tool_class, self.world.component_manager)
    
    async def _register_agent_builtin_tools(self, entity: Entity, agent: Agent):
        """Register built-in tools assigned to the agent in the database."""
        from sqlalchemy.orm import joinedload
        from finalboss.builtin_tools.registry import builtin_tool_registry
        
        # Get all enabled built-in tools assigned to this agent
        agent_tool_assignments = self.db.query(AgentTool).options(
            joinedload(AgentTool.tool)
        ).filter(
            AgentTool.agent_id == agent.id,
            AgentTool.is_enabled == True
        ).all()
        
        logger.info(f"Found {len(agent_tool_assignments)} tool assignments for agent {agent.name}")
        
        # Create tool adapters for built-in tools
        mcp_system = self.world.get_system(MCPToolSystem)
        builtin_tools_registered = 0
        
        for assignment in agent_tool_assignments:
            tool = assignment.tool
            logger.debug(f"Processing tool assignment: {tool.slug if tool else 'None'}, type: {tool.tool_type if tool else 'None'}, enabled: {tool.is_enabled if tool else 'None'}")
            
            if tool and tool.is_enabled and tool.tool_type == 'built_in':
                # Create an adapter that wraps the existing tool
                tool_adapter = self._create_builtin_tool_adapter(tool, assignment.config_overrides or {})
                
                if mcp_system and tool_adapter:
                    # Register with both the registry and MCP system
                    builtin_tool_registry.register_tool_for_entity(entity.id, tool_adapter)
                    builtin_tools_registered += 1
                    logger.info(f"Registered built-in tool {tool.slug} for agent {agent.name} (entity {entity.id})")
                else:
                    logger.warning(f"Failed to create adapter for tool {tool.slug}")
        
        logger.info(f"Registered {builtin_tools_registered} built-in tools for agent {agent.name}")
    
    def _create_builtin_tool_adapter(self, db_tool: Tool, config_overrides: dict):
        """Create a BuiltinTool adapter for a database tool record."""
        from finalboss.builtin_tools.base import BuiltinTool
        from finalboss.builtin_tools.web_search import WebSearchTool
        from finalboss.builtin_tools.web_fetch.web_fetch_tool import WebFetchTool
        
        # Map database tool slugs to actual tool implementations
        TOOL_IMPLEMENTATIONS = {
            'web-search': WebSearchTool,
            'web-fetch': WebFetchTool
        }
        
        tool_impl = TOOL_IMPLEMENTATIONS.get(db_tool.slug)
        if not tool_impl:
            logger.warning(f"No implementation found for built-in tool: {db_tool.slug}, available: {list(TOOL_IMPLEMENTATIONS.keys())}")
            return None
        
        logger.debug(f"Found implementation for {db_tool.slug}: {tool_impl.__name__}")
        
        # Create an adapter class that implements BuiltinTool interface
        class ToolAdapter(BuiltinTool):
            name = db_tool.slug
            description = db_tool.description
            parameters = db_tool.input_schema or {}
            category = db_tool.category if db_tool.category else 'builtin'
            
            @classmethod
            async def execute(cls, **kwargs):
                """Execute the wrapped tool."""
                try:
                    # Apply config overrides
                    merged_config = {**kwargs, **config_overrides}
                    
                    # Create tool instance and call execute with parameters dict
                    tool_instance = tool_impl()
                    result = await tool_instance.execute(merged_config)
                    return result
                except Exception as e:
                    logger.error(f"Error executing {cls.name}: {e}")
                    return {
                        "success": False,
                        "error": str(e)
                    }
        
        return ToolAdapter
    
    async def get_agent(self, agent_id: UUID) -> Optional[Agent]:
        """Get an agent by ID."""
        from sqlalchemy.orm import joinedload
        agent = self.db.query(Agent).options(joinedload(Agent.inference_backend)).filter(Agent.id == agent_id).first()
        
        # Ensure entity exists if agent is active
        if agent and agent.status == AgentStatus.ACTIVE:
            if agent_id not in self.entity_map:
                # Recreate entity if missing
                entity = await self._create_ecs_entity(agent)
                self.entity_map[agent_id] = entity
                self.agent_map[entity.id] = agent
        
        return agent
    
    def get_agent_status(self, agent_id: UUID) -> Dict[str, Any]:
        """Get the current status of an agent in the ECS world."""
        # Check if agent exists in database
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            return {
                "status": "not_found",
                "entity_id": None,
                "ai_state": None,
                "pending_messages": 0,
                "pending_tasks": 0,
                "active_task": None,
                "memory_count": 0
            }
        
        # Check if agent is active in ECS
        if agent_id not in self.entity_map:
            return {
                "status": "inactive",
                "entity_id": None,
                "ai_state": None,
                "pending_messages": 0,
                "pending_tasks": 0,
                "active_task": None,
                "memory_count": 0
            }
        
        entity = self.entity_map[agent_id]
        
        # Get AI component state
        ai_comp = self.world.get_component(entity, AIComponent)
        ai_state = None
        if ai_comp:
            ai_state = ai_comp.state.value if hasattr(ai_comp.state, 'value') else str(ai_comp.state)
        
        # Get message component for pending messages
        msg_comp = self.world.get_component(entity, MessageComponent)
        pending_messages = len(msg_comp.incoming_messages) if msg_comp else 0
        
        # Get task component for task info
        task_comp = self.world.get_component(entity, TaskComponent)
        pending_tasks = 0
        active_task = None
        if task_comp:
            pending_tasks = len([t for t in task_comp.task_queue if t["status"] == "pending"])
            active_tasks = [t for t in task_comp.task_queue if t["status"] == "in_progress"]
            if active_tasks:
                # Return active task description as a string
                active_task = active_tasks[0]["description"]
        
        # Get memory component
        memory_comp = self.world.get_component(entity, MemoryComponent)
        memory_count = len(memory_comp.short_term_memory) if memory_comp else 0
        
        return {
            "status": "active",
            "entity_id": str(entity.id),
            "ai_state": ai_state,
            "pending_messages": pending_messages,
            "pending_tasks": pending_tasks,
            "active_task": active_task,
            "memory_count": memory_count
        }
    
    async def update_agent(
        self,
        agent_id: UUID,
        update_data: AgentUpdate
    ) -> Optional[Agent]:
        """Update an agent in both database and ECS."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None
        
        # Update database
        for field, value in update_data.dict(exclude_unset=True).items():
            setattr(agent, field, value)
        
        self.db.commit()
        self.db.refresh(agent)
        
        # Update ECS entity if it exists
        if agent_id in self.entity_map:
            entity = self.entity_map[agent_id]
            
            # Update AI component
            if update_data.default_temperature is not None or update_data.default_max_tokens is not None:
                ai_comp = self.world.get_component(entity, AIComponent)
                if ai_comp:
                    if update_data.default_temperature is not None:
                        ai_comp.temperature = update_data.default_temperature
                    if update_data.default_max_tokens is not None:
                        ai_comp.max_tokens = update_data.default_max_tokens
            
            # Update identity
            if update_data.name is not None or update_data.description is not None:
                identity = self.world.get_component(entity, IdentityComponent)
                if identity:
                    if update_data.name:
                        identity.name = update_data.name
                    if update_data.description:
                        identity.description = update_data.description
        
        return agent
    
    async def delete_agent(self, agent_id: UUID) -> bool:
        """Delete an agent from both database and ECS."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return False
        
        # Remove from ECS if exists
        if agent_id in self.entity_map:
            entity = self.entity_map[agent_id]
            self.world.destroy_entity(entity)
            del self.entity_map[agent_id]
            if entity.id in self.agent_map:
                del self.agent_map[entity.id]
        
        # Delete from database
        self.db.delete(agent)
        self.db.commit()
        
        logger.info(f"Deleted agent {agent.name}")
        return True
    
    async def assign_tool(
        self,
        agent_id: UUID,
        tool_id: UUID,
        configuration: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Assign a tool to an agent."""
        agent = await self.get_agent(agent_id)
        tool = self.db.query(Tool).filter(Tool.id == tool_id).first()
        
        if not agent or not tool:
            return False
        
        # Create database assignment
        assignment = AgentTool(
            agent_id=agent_id,
            tool_id=tool_id,
            configuration=configuration or {},
            enabled=True
        )
        self.db.add(assignment)
        self.db.commit()
        
        # Update ECS entity
        if agent_id in self.entity_map:
            entity = self.entity_map[agent_id]
            mcp_system = self.world.get_system(MCPToolSystem)
            
            if mcp_system and tool.tool_type == "mcp":
                # Add MCP server to entity
                mcp_comp = self.world.get_component(entity, MCPClientComponent)
                if not mcp_comp:
                    mcp_comp = MCPClientComponent()
                    self.world.add_component(entity, mcp_comp)
                
                await mcp_comp.add_server(
                    tool.name,
                    tool.mcp_server_command,
                    tool.mcp_server_args or [],
                    tool.mcp_server_env or {}
                )
        
        return True
    
    async def query_agent(
        self,
        agent_id: UUID,
        query: QueryRequest,
        user_id: UUID
    ) -> QueryResponse:
        """Send a query to an agent through the ECS system."""
        agent = await self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        if agent_id not in self.entity_map:
            raise ValueError(f"Agent {agent_id} not active in ECS")
        
        entity = self.entity_map[agent_id]
        
        # Create database query record
        db_query = AgentQuery(
            agent_id=agent_id,
            user_id=user_id,
            query=query.query,
            context=query.context,
            response="",  # Will be updated
            status="processing"
        )
        self.db.add(db_query)
        self.db.commit()
        
        # Send message to agent through ECS
        message_comp = self.world.get_component(entity, MessageComponent)
        if message_comp:
            message_comp.add_message("user", query.query, metadata={
                "query_id": str(db_query.id),
                "user_id": str(user_id),
                "context": query.context,
                "enable_tasks": query.enable_tasks
            })
        
        # Wait for response (with timeout)
        response = await self._wait_for_response(entity, db_query.id, timeout=30)
        
        # Update database record
        db_query.response = response.get("content", "")
        db_query.status = "completed"
        db_query.metadata = response.get("metadata", {})
        self.db.commit()
        
        return QueryResponse(
            id=db_query.id,
            query=db_query.query,
            response=db_query.response,
            metadata=db_query.metadata,
            created_at=db_query.created_at
        )
    
    async def _wait_for_response(
        self,
        entity: Entity,
        query_id: UUID,
        timeout: float = 30
    ) -> Dict[str, Any]:
        """Wait for agent response from ECS."""
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            message_comp = self.world.get_component(entity, MessageComponent)
            
            if message_comp and message_comp.outbox:
                for message in message_comp.outbox:
                    if message.metadata.get("query_id") == str(query_id):
                        # Found response
                        response = {
                            "content": message.content,
                            "metadata": message.metadata
                        }
                        message_comp.outbox.remove(message)
                        return response
            
            await asyncio.sleep(0.1)
        
        raise TimeoutError(f"No response from agent within {timeout} seconds")
    
    async def create_chat_session(
        self,
        agent_id: UUID,
        user_id: UUID,
        title: Optional[str] = None
    ) -> AgentChatSession:
        """Create a new chat session with an agent."""
        agent = await self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        session = AgentChatSession(
            agent_id=agent_id,
            user_id=user_id,
            title=title or f"Chat with {agent.name}",
            started_at=datetime.utcnow(),
            status="active"
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        # Initialize session in ECS
        if agent_id in self.entity_map:
            entity = self.entity_map[agent_id]
            memory_comp = self.world.get_component(entity, MemoryComponent)
            if memory_comp:
                memory_comp.add_memory(
                    f"Started chat session {session.id}",
                    {"session_id": str(session.id), "user_id": str(user_id)}
                )
        
        return session
    
    async def send_chat_message(
        self,
        session_id: UUID,
        content: str,
        user_id: UUID
    ) -> AgentChatMessage:
        """Send a message in a chat session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id
        ).first()
        
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # Create message record
        message = AgentChatMessage(
            session_id=session_id,
            role="user",
            content=content,
            user_id=user_id
        )
        
        self.db.add(message)
        self.db.commit()
        
        # Send to ECS
        if session.agent_id in self.entity_map:
            entity = self.entity_map[session.agent_id]
            message_comp = self.world.get_component(entity, MessageComponent)
            
            if message_comp:
                message_comp.add_message("user", content, metadata={
                    "session_id": str(session_id),
                    "message_id": str(message.id),
                    "user_id": str(user_id)
                })
                
                # Get response
                response = await self._wait_for_chat_response(entity, message.id)
                
                # Save assistant response
                assistant_message = AgentChatMessage(
                    session_id=session_id,
                    role="assistant",
                    content=response["content"],
                    metadata=response.get("metadata", {})
                )
                
                self.db.add(assistant_message)
                self.db.commit()
                
                return assistant_message
        
        raise ValueError(f"Agent {session.agent_id} not active")
    
    async def _wait_for_chat_response(
        self,
        entity: Entity,
        message_id: UUID,
        timeout: float = 30
    ) -> Dict[str, Any]:
        """Wait for chat response from agent."""
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            message_comp = self.world.get_component(entity, MessageComponent)
            
            if message_comp and message_comp.outbox:
                for message in message_comp.outbox:
                    if message.metadata.get("reply_to") == str(message_id):
                        response = {
                            "content": message.content,
                            "metadata": message.metadata
                        }
                        message_comp.outbox.remove(message)
                        return response
            
            await asyncio.sleep(0.1)
        
        return {
            "content": "I'm still thinking...",
            "metadata": {"timeout": True}
        }
    
    async def get_all_agents(self, organization_id: UUID) -> List[Agent]:
        """Get all agents for an organization."""
        agents = self.db.query(Agent).filter(
            Agent.organization_id == organization_id
        ).all()
        
        # Ensure active agents have entities
        for agent in agents:
            if agent.status == AgentStatus.ACTIVE and agent.id not in self.entity_map:
                entity = await self._create_ecs_entity(agent)
                self.entity_map[agent.id] = entity
                self.agent_map[entity.id] = agent
        
        return agents