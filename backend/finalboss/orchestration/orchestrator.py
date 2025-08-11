"""High-level orchestrator for managing complex multi-agent scenarios."""

import asyncio
import time
import structlog
from typing import Dict, List, Any, Optional, Set, Callable
from uuid import UUID
from ..core import World, Entity
from ..ai.components import (
    AIComponent, GoalComponent
)
from ..components.identity import IdentityComponent
from ..components.message import MessageComponent
from .agent_factory import AgentFactory
from ..utils.logging_config import LoggingMixin, get_orchestrator_logger

logger = get_orchestrator_logger()


class Scenario:
    """Represents a multi-agent scenario with specific objectives."""

    def __init__(
        self,
        name: str,
        description: str,
        duration: Optional[float] = None,
        success_conditions: Optional[List[Callable]] = None,
        failure_conditions: Optional[List[Callable]] = None
    ):
        self.name = name
        self.description = description
        self.duration = duration
        self.success_conditions = success_conditions or []
        self.failure_conditions = failure_conditions or []
        self.start_time = 0.0
        self.status = "pending"  # pending, running, completed, failed


class AgentOrchestrator(LoggingMixin):
    """Orchestrates complex multi-agent scenarios and emergent behaviors."""

    def __init__(self, world: World):
        super().__init__()
        self.world = world
        self.agent_factory = AgentFactory(world)
        self._active_scenarios: Dict[str, Scenario] = {}
        self._agent_groups: Dict[str, List[Entity]] = {}
        self._orchestration_rules: List[Callable] = []
        self._scenario_stats = {}

        logger.info(
            "Agent Orchestrator initialized",
            world_target_fps=world.target_fps,
            systems_count=len(world.system_manager.get_all_systems())
        )

    async def run_scenario(
        self,
        scenario: Scenario,
        agent_configurations: List[Dict[str, Any]],
        environment_setup: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Run a complete multi-agent scenario."""
        scenario_start = time.perf_counter()

        logger.info(
            "Starting scenario",
            scenario=scenario.name,
            description=scenario.description,
            agent_count=len(agent_configurations),
            duration_limit=scenario.duration,
            success_conditions_count=len(scenario.success_conditions),
            environment_setup=bool(environment_setup)
        )

        # Setup environment if specified
        if environment_setup:
            env_start = time.perf_counter()
            await self._setup_environment(environment_setup)
            env_time = (time.perf_counter() - env_start) * 1000
            logger.info("Environment setup complete", setup_time_ms=f"{env_time:.2f}")

        # Spawn agents for the scenario
        agent_start = time.perf_counter()
        agents = self.agent_factory.spawn_agent_group(
            agent_configurations,
            formation=environment_setup.get("formation", "circle") if environment_setup else "circle",
            center_position=environment_setup.get("center", (0.0, 0.0, 0.0)) if environment_setup else (0.0, 0.0, 0.0),
            spacing=environment_setup.get("spacing", 10.0) if environment_setup else 10.0
        )
        agent_spawn_time = (time.perf_counter() - agent_start) * 1000

        logger.info(
            "Agents spawned",
            agent_count=len(agents),
            spawn_time_ms=f"{agent_spawn_time:.2f}",
            formation=environment_setup.get("formation", "circle") if environment_setup else "circle"
        )

        # Log individual agent details
        for i, (agent, config) in enumerate(zip(agents, agent_configurations)):
            identity = self.world.get_component(agent, IdentityComponent)
            position = self.world.get_component(agent, PositionComponent)

            logger.info(
                "Agent configured",
                agent_index=i,
                agent_id=str(agent.id),
                name=config.get("name", "Unknown"),
                template=config.get("template", "default"),
                goals=config.get("goals", []),
                position=(f"{position.x:.2f}", f"{position.y:.2f}", f"{position.z:.2f}") if position else "unknown"
            )

        # Register scenario and agents
        scenario.start_time = self.world.simulation_time
        scenario.status = "running"
        self._active_scenarios[scenario.name] = scenario
        self._agent_groups[scenario.name] = agents

        # Initialize scenario stats
        self._scenario_stats[scenario.name] = {
            'start_time': scenario_start,
            'agents_created': len(agents),
            'environment_setup_time': env_time if environment_setup else 0,
            'agent_spawn_time': agent_spawn_time,
            'condition_checks': 0,
            'emergent_behaviors': []
        }

        logger.info(
            "Scenario execution beginning",
            scenario=scenario.name,
            simulation_time=f"{self.world.simulation_time:.2f}s",
            world_entities=self.world.entity_manager.entity_count()
        )

        # Run scenario
        results = await self._execute_scenario(scenario, agents)

        # Cleanup and finalize results
        scenario.status = "completed" if results["success"] else "failed"
        total_time = (time.perf_counter() - scenario_start) * 1000

        results.update({
            'total_execution_time_ms': total_time,
            'scenario_stats': self._scenario_stats.get(scenario.name, {})
        })

        logger.info(
            "Scenario completed",
            scenario=scenario.name,
            success=results["success"],
            duration_seconds=f"{results['duration']:.2f}",
            total_execution_time_ms=f"{total_time:.2f}",
            final_entity_count=self.world.entity_manager.entity_count(),
            communication_messages=results['communication_patterns']['total_messages'],
            emergent_behaviors=len(results.get('emergent_behaviors', []))
        )

        return results

    async def _setup_environment(self, setup_config: Dict[str, Any]) -> None:
        """Setup the environment for a scenario."""
        logger.debug("Setting up environment", config_keys=list(setup_config.keys()))

        # Create environmental entities if needed
        if "obstacles" in setup_config:
            obstacle_count = len(setup_config["obstacles"])
            logger.info("Creating obstacles", count=obstacle_count)
            for i, obstacle in enumerate(setup_config["obstacles"]):
                logger.debug(f"Creating obstacle {i+1}/{obstacle_count}", obstacle_config=obstacle)

        if "resources" in setup_config:
            resource_count = len(setup_config["resources"])
            logger.info("Creating resources", count=resource_count)
            for i, resource in enumerate(setup_config["resources"]):
                logger.debug(f"Creating resource {i+1}/{resource_count}", resource_config=resource)

    async def _execute_scenario(self, scenario: Scenario, agents: List[Entity]) -> Dict[str, Any]:
        """Execute a scenario and monitor for completion conditions."""
        execution_start = time.perf_counter()

        logger.info(
            "Beginning scenario execution loop",
            scenario=scenario.name,
            agent_count=len(agents),
            duration_limit=scenario.duration,
            success_conditions=len(scenario.success_conditions)
        )

        start_time = self.world.simulation_time
        condition_check_interval = 1.0  # Check conditions every second
        last_condition_check = 0.0
        condition_checks = 0
        elapsed_time = 0.0  # Initialize elapsed_time at the start

        results = {
            "success": False,
            "duration": 0.0,
            "reason": "",
            "agent_performance": {},
            "communication_patterns": {"total_messages": 0, "communication_density": 0.0},
            "emergent_behaviors": []
        }

        try:
            while scenario.status == "running":
                cycle_start = time.perf_counter()

                # Run one simulation step
                await self.world.step()
                current_time = self.world.simulation_time
                elapsed_time = current_time - start_time

                # Check conditions periodically
                if (current_time - last_condition_check) >= condition_check_interval:
                    condition_checks += 1
                    last_condition_check = current_time

                    logger.debug(
                        "Checking scenario conditions",
                        scenario=scenario.name,
                        elapsed_time=f"{elapsed_time:.2f}s",
                        condition_check=condition_checks
                    )

                    # Check success conditions
                    for i, condition in enumerate(scenario.success_conditions):
                        try:
                            if await condition(self.world, agents):
                                results["success"] = True
                                results["reason"] = f"Success condition {i+1} met"
                                logger.info(
                                    "Scenario success condition met",
                                    scenario=scenario.name,
                                    condition_index=i+1,
                                    elapsed_time=f"{elapsed_time:.2f}s"
                                )
                                break
                        except Exception as e:
                            logger.error(
                                "Error evaluating success condition",
                                scenario=scenario.name,
                                condition_index=i+1,
                                error=str(e)
                            )

                    # Check failure conditions
                    if not results["success"]:
                        for i, condition in enumerate(scenario.failure_conditions):
                            try:
                                if await condition(self.world, agents):
                                    results["reason"] = f"Failure condition {i+1} met"
                                    logger.warning(
                                        "Scenario failure condition met",
                                        scenario=scenario.name,
                                        condition_index=i+1,
                                        elapsed_time=f"{elapsed_time:.2f}s"
                                    )
                                    break
                            except Exception as e:
                                logger.error(
                                    "Error evaluating failure condition",
                                    scenario=scenario.name,
                                    condition_index=i+1,
                                    error=str(e)
                                )

                # Check timeout
                if scenario.duration and elapsed_time is not None and elapsed_time >= scenario.duration:
                    results["reason"] = "Duration timeout reached"
                    logger.info(
                        "Scenario timeout reached",
                        scenario=scenario.name,
                        duration_limit=scenario.duration,
                        elapsed_time=f"{elapsed_time:.2f}s"
                    )
                    break

                # Break if success or failure condition met
                if results["success"] or results.get("reason"):
                    break

                cycle_time = (time.perf_counter() - cycle_start) * 1000
                if cycle_time > 50:  # Log slow cycles
                    logger.debug(
                        "Slow execution cycle",
                        scenario=scenario.name,
                        cycle_time_ms=f"{cycle_time:.2f}"
                    )

        except Exception as e:
            import traceback
            logger.error(
                "Error during scenario execution",
                scenario=scenario.name,
                error=str(e),
                elapsed_time=f"{elapsed_time:.2f}s",
                traceback=traceback.format_exc()
            )
            results["reason"] = f"Execution error: {str(e)}"

        # Finalize results
        results["duration"] = elapsed_time
        execution_time = (time.perf_counter() - execution_start) * 1000

        # Update scenario stats
        if scenario.name in self._scenario_stats:
            self._scenario_stats[scenario.name].update({
                'condition_checks': condition_checks,
                'execution_time_ms': execution_time,
                'final_simulation_time': self.world.simulation_time
            })

        # Collect agent performance data
        results["agent_performance"] = await self._collect_agent_performance(agents)

        # Collect communication patterns
        results["communication_patterns"] = await self._analyze_communication_patterns(agents)

        logger.info(
            "Scenario execution completed",
            scenario=scenario.name,
            success=results["success"],
            reason=results["reason"],
            duration=f"{results['duration']:.2f}s",
            execution_time_ms=f"{execution_time:.2f}",
            condition_checks=condition_checks
        )

        return results

    async def _collect_agent_performance(self, agents: List[Entity]) -> Dict[str, Any]:
        """Collect performance data for all agents."""
        performance = {}

        for agent in agents:
            identity = self.world.get_component(agent, IdentityComponent)
            goal_comp = self.world.get_component(agent, GoalComponent)
            ai_comp = self.world.get_component(agent, AIComponent)

            if identity:
                perf_data = {
                    "name": identity.name,
                    "type": identity.agent_type,
                    "goal_completion": 0.0,
                    "state": ai_comp.state.value if ai_comp else "unknown"
                }

                if goal_comp:
                    # Count current goals: primary_goal (if exists) + secondary_goals
                    current_goal_count = 0
                    if goal_comp.primary_goal:
                        current_goal_count += 1
                    current_goal_count += len(goal_comp.secondary_goals)

                    total_goals = current_goal_count + len(goal_comp.completed_goals)
                    if total_goals > 0:
                        perf_data["goal_completion"] = len(goal_comp.completed_goals) / total_goals

                performance[str(agent.id)] = perf_data

        logger.debug("Agent performance collected", agent_count=len(performance))
        return performance

    async def _analyze_communication_patterns(self, agents: List[Entity]) -> Dict[str, Any]:
        """Analyze communication patterns among agents."""
        total_messages = 0

        for agent in agents:
            message_comp = self.world.get_component(agent, MessageComponent)
            if message_comp:
                total_messages += len(message_comp.sent_messages)

        communication_density = total_messages / len(agents) if agents else 0.0
        
        return {
            "total_messages": total_messages,
            "communication_density": communication_density,
            "active_agents": len(agents)
        }
