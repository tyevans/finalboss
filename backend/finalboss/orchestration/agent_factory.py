"""Agent factory for creating and configuring different types of AI agents."""

import asyncio
from typing import Dict, Any, Optional, List, Type
from uuid import UUID
from ..core import World, Entity
from ..components import (
    PositionComponent, VelocityComponent, AIComponent, GoalComponent,
    MemoryComponent, MessageComponent, IdentityComponent, TagComponent,
    MCPClientComponent
)


class AgentTemplate:
    """Template for creating agents with predefined configurations."""

    def __init__(
        self,
        name: str,
        agent_type: str,
        default_components: Dict[Type, Dict[str, Any]],
        default_goals: List[str] = None,
        default_capabilities: List[str] = None
    ):
        self.name = name
        self.agent_type = agent_type
        self.default_components = default_components
        self.default_goals = default_goals or []
        self.default_capabilities = default_capabilities or []


class AgentFactory:
    """Factory for creating and spawning AI agents in the simulation."""

    def __init__(self, world: World):
        self.world = world
        self._templates: Dict[str, AgentTemplate] = {}
        self._agent_counter = 0
        self._setup_default_templates()

    def _setup_default_templates(self) -> None:
        """Set up default agent templates."""

        # Explorer Agent Template
        explorer_template = AgentTemplate(
            name="Explorer",
            agent_type="explorer",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.8,
                    "decision_frequency": 2.0
                },
                IdentityComponent: {
                    "agent_type": "explorer",
                    "description": "An agent that explores and maps the environment"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 5.0},
                MemoryComponent: {"short_term_capacity": 30},
                MessageComponent: {},
                GoalComponent: {}
            },
            default_goals=["Explore the environment", "Map unknown areas", "Report findings"],
            default_capabilities=["navigation", "observation", "reporting"]
        )

        # Communicator Agent Template
        communicator_template = AgentTemplate(
            name="Communicator",
            agent_type="communicator",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.6,
                    "decision_frequency": 1.0
                },
                IdentityComponent: {
                    "agent_type": "communicator",
                    "description": "An agent specialized in communication and coordination"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 200},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 50}
            },
            default_goals=["Facilitate communication", "Coordinate between agents", "Maintain group cohesion"],
            default_capabilities=["messaging", "coordination", "mediation"]
        )

        # Builder Agent Template
        builder_template = AgentTemplate(
            name="Builder",
            agent_type="builder",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.4,
                    "decision_frequency": 3.0
                },
                IdentityComponent: {
                    "agent_type": "builder",
                    "description": "An agent that constructs and modifies the environment"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 3.0},
                MessageComponent: {},
                GoalComponent: {},
                MemoryComponent: {}
            },
            default_goals=["Build structures", "Modify environment", "Create tools"],
            default_capabilities=["construction", "planning", "resource_management"]
        )

        # Supplier Agent Template
        supplier_template = AgentTemplate(
            name="Supplier",
            agent_type="supplier",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.5,
                    "decision_frequency": 2.5
                },
                IdentityComponent: {
                    "agent_type": "supplier",
                    "description": "An agent that manages and supplies resources to other agents"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 4.0},
                MessageComponent: {"max_inbox_size": 100},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 40}
            },
            default_goals=["Supply materials", "Monitor inventory", "Optimize resource distribution"],
            default_capabilities=["resource_management", "inventory_tracking", "logistics"]
        )

        # Trader Agent Template
        trader_template = AgentTemplate(
            name="Trader",
            agent_type="trader",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.7,
                    "decision_frequency": 2.0
                },
                IdentityComponent: {
                    "agent_type": "trader",
                    "description": "An agent that engages in commerce and trading activities"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 100},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 50}
            },
            default_goals=["Maximize profit", "Build trading relationships", "Manage inventory efficiently"],
            default_capabilities=["negotiation", "resource_valuation", "market_analysis"]
        )

        # Soldier Agent Template
        soldier_template = AgentTemplate(
            name="Soldier",
            agent_type="soldier",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.5,
                    "decision_frequency": 1.5
                },
                IdentityComponent: {
                    "agent_type": "soldier",
                    "description": "A military agent specialized in combat and tactical operations"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 4.0},
                MessageComponent: {"max_inbox_size": 75},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 35}
            },
            default_goals=["Complete mission objectives", "Protect allies", "Maintain formation"],
            default_capabilities=["combat", "tactics", "reconnaissance", "equipment_management"]
        )

        # Librarian Agent Template
        librarian_template = AgentTemplate(
            name="Librarian",
            agent_type="librarian",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.6,
                    "decision_frequency": 2.5
                },
                IdentityComponent: {
                    "agent_type": "librarian",
                    "description": "A knowledgeable agent that assists with research and information"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 150},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 80}
            },
            default_goals=["Assist visitors", "Maintain collection", "Share knowledge"],
            default_capabilities=["research", "cataloging", "recommendation", "customer_service"]
        )

        # Curator Agent Template
        curator_template = AgentTemplate(
            name="Curator",
            agent_type="curator",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.6,
                    "decision_frequency": 2.0
                },
                IdentityComponent: {
                    "agent_type": "curator",
                    "description": "A museum expert who manages exhibitions and educates visitors"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 100},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 70}
            },
            default_goals=["Manage exhibitions", "Educate visitors", "Preserve artifacts"],
            default_capabilities=["education", "preservation", "exhibition_design", "visitor_engagement"]
        )

        # Survivor Agent Template
        survivor_template = AgentTemplate(
            name="Survivor",
            agent_type="survivor",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.8,
                    "decision_frequency": 1.8
                },
                IdentityComponent: {
                    "agent_type": "survivor",
                    "description": "An agent focused on survival and resource management in harsh conditions"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 3.5},
                MessageComponent: {"max_inbox_size": 60},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 40}
            },
            default_goals=["Gather resources", "Ensure group survival", "Maintain morale"],
            default_capabilities=["resource_gathering", "crafting", "group_coordination", "survival_skills"]
        )

        # Scientist Agent Template
        scientist_template = AgentTemplate(
            name="Scientist",
            agent_type="scientist",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.7,
                    "decision_frequency": 2.5
                },
                IdentityComponent: {
                    "agent_type": "scientist",
                    "description": "A research-focused agent specialized in analysis and discovery"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 80},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 90}
            },
            default_goals=["Conduct research", "Analyze data", "Make discoveries"],
            default_capabilities=["analysis", "experimentation", "data_collection", "hypothesis_formation"]
        )

        # Security Agent Template
        security_template = AgentTemplate(
            name="Security",
            agent_type="security",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.4,
                    "decision_frequency": 1.0
                },
                IdentityComponent: {
                    "agent_type": "security",
                    "description": "A vigilant agent responsible for safety and security"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 5.0},
                MessageComponent: {"max_inbox_size": 50},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 30}
            },
            default_goals=["Maintain security", "Protect assets", "Monitor for threats"],
            default_capabilities=["surveillance", "threat_assessment", "emergency_response", "crowd_control"]
        )

        # Visitor Agent Template
        visitor_template = AgentTemplate(
            name="Visitor",
            agent_type="visitor",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.9,
                    "decision_frequency": 3.0
                },
                IdentityComponent: {
                    "agent_type": "visitor",
                    "description": "A curious agent seeking information or experiences"
                },
                PositionComponent: {},
                VelocityComponent: {"max_speed": 2.5},
                MessageComponent: {"max_inbox_size": 40},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 25}
            },
            default_goals=["Find information", "Learn new things", "Enjoy experience"],
            default_capabilities=["inquiry", "observation", "learning", "social_interaction"]
        )

        # Coordinator Agent Template (specialized for research coordination)
        coordinator_template = AgentTemplate(
            name="Coordinator",
            agent_type="coordinator",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.5,
                    "decision_frequency": 1.5
                },
                IdentityComponent: {
                    "agent_type": "coordinator",
                    "description": "An agent specialized in coordinating team activities and strategic planning"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 150},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 60}
            },
            default_goals=["Coordinate team activities", "Make strategic decisions", "Ensure goal achievement"],
            default_capabilities=["strategic_planning", "team_coordination", "decision_making", "oversight"]
        )

        # Researcher Agent Template (specialized for investigation and analysis)
        researcher_template = AgentTemplate(
            name="Researcher",
            agent_type="researcher",
            default_components={
                AIComponent: {
                    "reasoning_model": "gpt-4",
                    "temperature": 0.7,
                    "decision_frequency": 2.0
                },
                IdentityComponent: {
                    "agent_type": "researcher",
                    "description": "An agent specialized in research, investigation, and analysis"
                },
                PositionComponent: {},
                MessageComponent: {"max_inbox_size": 100},
                GoalComponent: {},
                MemoryComponent: {"short_term_capacity": 80}
            },
            default_goals=["Conduct thorough research", "Analyze information", "Report findings"],
            default_capabilities=["research", "analysis", "investigation", "data_collection", "reporting"]
        )

        self._templates["explorer"] = explorer_template
        self._templates["communicator"] = communicator_template
        self._templates["builder"] = builder_template
        self._templates["supplier"] = supplier_template
        self._templates["trader"] = trader_template
        self._templates["soldier"] = soldier_template
        self._templates["librarian"] = librarian_template
        self._templates["curator"] = curator_template
        self._templates["survivor"] = survivor_template
        self._templates["scientist"] = scientist_template
        self._templates["security"] = security_template
        self._templates["visitor"] = visitor_template
        self._templates["coordinator"] = coordinator_template
        self._templates["researcher"] = researcher_template

    def register_template(self, template: AgentTemplate) -> None:
        """Register a new agent template."""
        self._templates[template.name.lower()] = template

    def create_agent(
        self,
        template_name: str,
        name: Optional[str] = None,
        position: tuple = (0.0, 0.0, 0.0),
        custom_goals: Optional[List[str]] = None,
        custom_config: Optional[Dict[str, Any]] = None
    ) -> Entity:
        """Create an agent from a template."""

        template = self._templates.get(template_name.lower())
        if not template:
            raise ValueError(f"Unknown agent template: {template_name}")

        # Create entity
        entity = self.world.create_entity()

        # Generate unique name if not provided
        if not name:
            self._agent_counter += 1
            name = f"{template.name}_{self._agent_counter}"

        # Create and add components
        for component_type, default_config in template.default_components.items():
            config = default_config.copy()

            # Apply custom configuration
            if custom_config and component_type.__name__ in custom_config:
                config.update(custom_config[component_type.__name__])

            # Special handling for specific components
            if component_type == IdentityComponent:
                config["name"] = name
                config["capabilities"] = set(template.default_capabilities)

            elif component_type == PositionComponent:
                config["x"], config["y"], config["z"] = position

            elif component_type == GoalComponent:
                goals = custom_goals or template.default_goals
                if goals:
                    config["primary_goal"] = goals[0]
                    config["secondary_goals"] = goals[1:] if len(goals) > 1 else []
                    config["goal_priorities"] = {goal: 1.0 for goal in goals}
                    config["goal_progress"] = {goal: 0.0 for goal in goals}

            # Create and add component
            component = component_type(**config)
            self.world.add_component(entity, component)

        return entity

    def spawn_agent_group(
        self,
        group_config: List[Dict[str, Any]],
        formation: str = "circle",
        center_position: tuple = (0.0, 0.0, 0.0),
        spacing: float = 5.0
    ) -> List[Entity]:
        """Spawn a group of agents in a formation."""

        agents = []
        positions = self._calculate_formation_positions(
            len(group_config), formation, center_position, spacing
        )

        for i, config in enumerate(group_config):
            position = positions[i] if i < len(positions) else center_position

            # Handle MCP configuration at the top level
            custom_config = config.get("config", {})
            
            # If there's an mcp_config at the top level, create MCP client component
            mcp_client = None
            mcp_config = config.get("mcp_config")
            if mcp_config:
                # Create MCP client component from config
                try:
                    # Extract tool filtering settings from agent specialization
                    specialization = config.get("specialization", "")
                    tool_filters = self._get_tool_filters_for_specialization(specialization)
                    
                    mcp_client = MCPClientComponent.from_config_dict(
                        mcp_config,
                        auto_discovery=True,
                        discovery_interval=30.0,
                        max_connections=5,
                        **tool_filters  # Apply tool filtering based on specialization
                    )
                except Exception as e:
                    print(f"Warning: Failed to create MCP client for {config.get('name', 'unnamed agent')}: {e}")
                    mcp_client = None

            agent = self.create_agent(
                template_name=config["template"],
                name=config.get("name"),
                position=position,
                custom_goals=config.get("goals"),
                custom_config=custom_config
            )
            
            # Add MCP client component if successfully created
            if mcp_client:
                self.world.add_component(agent, mcp_client)
            
            agents.append(agent)

        return agents

    def _get_tool_filters_for_specialization(self, specialization: str) -> Dict[str, Any]:
        """Get tool access filters based on agent specialization."""
        specialization = specialization.lower()
        
        # Define tool access patterns for different specializations
        if specialization == "web_search_expert":
            return {
                "allowed_tool_categories": ["search"],
                "blocked_tool_categories": ["filesystem", "database"]
            }
        elif specialization == "content_analysis":
            return {
                "allowed_tool_categories": ["content", "search"],
                "blocked_tool_categories": ["filesystem", "database"]
            }
        elif specialization == "knowledge_management":
            return {
                "allowed_tool_categories": ["memory", "database"],
                "blocked_tool_categories": ["filesystem"]
            }
        elif specialization == "documentation":
            return {
                "allowed_tool_categories": ["filesystem", "content"],
                "blocked_tool_categories": ["database"]
            }
        elif specialization == "research_coordination":
            return {
                "allowed_tool_categories": ["search", "content", "memory"],
                "blocked_tool_categories": ["filesystem"]  # Coordinators don't directly manage files
            }
        else:
            # Default: no restrictions (access to all tools)
            return {
                "allowed_tool_categories": [],
                "blocked_tool_categories": []
            }

    def _calculate_formation_positions(
        self,
        count: int,
        formation: str,
        center: tuple,
        spacing: float
    ) -> List[tuple]:
        """Calculate positions for agents in a formation."""
        positions = []
        cx, cy, cz = center

        if formation == "circle":
            import math
            for i in range(count):
                angle = (2 * math.pi * i) / count
                x = cx + spacing * math.cos(angle)
                y = cy + spacing * math.sin(angle)
                positions.append((x, y, cz))

        elif formation == "line":
            for i in range(count):
                x = cx + (i - count//2) * spacing
                positions.append((x, cy, cz))

        elif formation == "grid":
            import math
            grid_size = math.ceil(math.sqrt(count))
            for i in range(count):
                row = i // grid_size
                col = i % grid_size
                x = cx + (col - grid_size//2) * spacing
                y = cy + (row - grid_size//2) * spacing
                positions.append((x, y, cz))

        else:  # random
            import random
            for _ in range(count):
                x = cx + random.uniform(-spacing, spacing)
                y = cy + random.uniform(-spacing, spacing)
                positions.append((x, y, cz))

        return positions

    def get_available_templates(self) -> List[str]:
        """Get list of available agent templates."""
        return list(self._templates.keys())
