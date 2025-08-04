"""World orchestration for the ECS architecture."""

import asyncio
import time
from typing import List, Type, Optional, Dict, Any
import structlog

from .entity import Entity, EntityManager
from .component import Component, ComponentManager
from .system import System, SystemManager
from ..utils.logging_config import LoggingMixin, get_world_logger

logger = get_world_logger()


class World(LoggingMixin):
    """The central orchestrator for the ECS world."""

    def __init__(self, target_fps: float = 60.0) -> None:
        super().__init__()
        self.entity_manager = EntityManager()
        self.component_manager = ComponentManager()
        self.system_manager = SystemManager()

        self.target_fps = target_fps
        self.target_delta_time = 1.0 / target_fps
        self.running = False
        self.paused = False

        self._simulation_time = 0.0
        self._frame_count = 0
        self._performance_stats: Dict[str, Any] = {}

        logger.info(
            "World initialized",
            target_fps=target_fps,
            target_delta_time=self.target_delta_time
        )

    async def initialize(self) -> None:
        """Initialize the world and all systems."""
        start_time = time.perf_counter()

        logger.info("Initializing FinalBoss world")

        await self.system_manager.initialize_all_systems()

        init_time = (time.perf_counter() - start_time) * 1000
        system_count = len(self.system_manager.get_all_systems())

        logger.info(
            "World initialization complete",
            duration_ms=init_time,
            system_count=system_count
        )

    async def cleanup(self) -> None:
        """Cleanup the world and all systems."""
        start_time = time.perf_counter()

        logger.info("Cleaning up FinalBoss world")

        await self.system_manager.cleanup_all_systems()

        cleanup_time = (time.perf_counter() - start_time) * 1000

        logger.info(
            "World cleanup complete",
            duration_ms=cleanup_time,
            final_entity_count=self.entity_manager.entity_count(),
            final_frame_count=self._frame_count,
            total_simulation_time=self._simulation_time
        )

    def create_entity(self) -> Entity:
        """Create a new entity in the world."""
        entity = self.entity_manager.create_entity()

        logger.debug(
            "Entity created",
            entity_id=str(entity.id),
            total_entities=self.entity_manager.entity_count()
        )

        return entity

    def destroy_entity(self, entity: Entity) -> None:
        """Destroy an entity and all its components."""
        entity_id = str(entity.id)
        component_count = len(self.component_manager.get_all_components_for_entity(entity.id))

        self.entity_manager.destroy_entity(entity)
        self.component_manager.remove_all_components_for_entity(entity.id)

        logger.debug(
            "Entity destroyed",
            entity_id=entity_id,
            components_removed=component_count,
            remaining_entities=self.entity_manager.entity_count()
        )

    def add_component(self, entity: Entity, component: Component) -> None:
        """Add a component to an entity."""
        self.component_manager.add_component(entity.id, component)
        self.entity_manager.add_component_to_mask(entity, type(component))

    def remove_component(self, entity: Entity, component_type: Type[Component]) -> Optional[Component]:
        """Remove a component from an entity."""
        component = self.component_manager.remove_component(entity.id, component_type)
        if component:
            self.entity_manager.remove_component_from_mask(entity, component_type)
        return component

    def get_component(self, entity: Entity, component_type: Type[Component]) -> Optional[Component]:
        """Get a component from an entity."""
        return self.component_manager.get_component(entity.id, component_type)

    def has_component(self, entity: Entity, component_type: Type[Component]) -> bool:
        """Check if an entity has a specific component."""
        return self.component_manager.has_component(entity.id, component_type)

    def add_system(self, system: System) -> None:
        """Add a system to the world."""
        self.system_manager.add_system(system)

    def remove_system(self, system_type: Type[System]) -> Optional[System]:
        """Remove a system from the world."""
        return self.system_manager.remove_system(system_type)

    def get_system(self, system_type: Type[System]) -> Optional[System]:
        """Get a system by type."""
        return self.system_manager.get_system(system_type)

    async def step(self, delta_time: Optional[float] = None) -> None:
        """Process one simulation step."""
        if self.paused:
            return

        step_delta = delta_time or self.target_delta_time
        step_start = time.perf_counter()

        # Process all systems
        await self.system_manager.process_all_systems(
            self.entity_manager,
            self.component_manager,
            step_delta
        )

        systems_time = time.perf_counter() - step_start

        # Cleanup destroyed entities
        cleanup_start = time.perf_counter()
        destroyed_count = self.entity_manager.cleanup_destroyed_entities()
        cleanup_time = time.perf_counter() - cleanup_start

        # Update simulation state
        self._simulation_time += step_delta
        self._frame_count += 1

        # Update performance stats
        total_step_time = time.perf_counter() - step_start
        current_fps = 1.0 / step_delta if step_delta > 0 else 0

        self._performance_stats.update({
            'frame_count': self._frame_count,
            'simulation_time': self._simulation_time,
            'process_time_ms': total_step_time * 1000,
            'systems_time_ms': systems_time * 1000,
            'cleanup_time_ms': cleanup_time * 1000,
            'entity_count': self.entity_manager.entity_count(),
            'destroyed_entities': destroyed_count,
            'fps': current_fps,
            'target_fps': self.target_fps
        })

        # Log performance every 60 frames or when there are significant events
        if self._frame_count % 60 == 0 or destroyed_count > 0:
            logger.info(
                "Simulation step performance",
                frame=self._frame_count,
                simulation_time=f"{self._simulation_time:.2f}s",
                step_duration_ms=f"{total_step_time * 1000:.2f}",
                systems_duration_ms=f"{systems_time * 1000:.2f}",
                cleanup_duration_ms=f"{cleanup_time * 1000:.2f}",
                entity_count=self.entity_manager.entity_count(),
                destroyed_entities=destroyed_count,
                current_fps=f"{current_fps:.1f}",
                target_fps=self.target_fps
            )

    async def run_simulation(self, steps: Optional[int] = None, duration: Optional[float] = None) -> None:
        """Run the simulation for a specified number of steps or duration."""
        if not self.running:
            await self.initialize()
            self.running = True

        logger.info(
            "Starting simulation",
            steps=steps,
            duration=duration,
            target_fps=self.target_fps,
            initial_entity_count=self.entity_manager.entity_count(),
            system_count=len(self.system_manager.get_all_systems())
        )

        try:
            start_time = time.perf_counter()
            step_count = 0

            while self.running:
                frame_start = time.perf_counter()

                await self.step()
                step_count += 1

                # Check termination conditions
                if steps and step_count >= steps:
                    logger.info("Simulation completed - step limit reached", steps_completed=step_count)
                    break

                if duration and (time.perf_counter() - start_time) >= duration:
                    logger.info("Simulation completed - duration limit reached",
                              duration_seconds=time.perf_counter() - start_time)
                    break

                # Frame rate limiting
                frame_time = time.perf_counter() - frame_start
                sleep_time = self.target_delta_time - frame_time
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)

        except Exception as e:
            logger.error(
                "Simulation error",
                error=str(e),
                simulation_time=self._simulation_time,
                frame_count=self._frame_count
            )
            raise
        finally:
            total_duration = time.perf_counter() - start_time
            logger.info(
                "Simulation ended",
                total_duration_seconds=f"{total_duration:.2f}",
                total_frames=self._frame_count,
                average_fps=f"{self._frame_count / total_duration:.1f}" if total_duration > 0 else "N/A",
                final_simulation_time=f"{self._simulation_time:.2f}s",
                final_entity_count=self.entity_manager.entity_count()
            )

    async def start(self) -> None:
        """Start the world (without running simulation loop)."""
        if not self.running:
            await self.initialize()
            self.running = True

    async def stop(self) -> None:
        """Stop the world and cleanup."""
        if self.running:
            self.running = False
            await self.cleanup()
            logger.info("Simulation stopped", stats=self._performance_stats)

    def pause(self) -> None:
        """Pause the simulation."""
        self.paused = True
        logger.info("Simulation paused")

    def resume(self) -> None:
        """Resume the simulation."""
        self.paused = False
        logger.info("Simulation resumed")

    @property
    def performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics."""
        return self._performance_stats.copy()

    @property
    def simulation_time(self) -> float:
        """Get the current simulation time."""
        return self._simulation_time

    @property
    def frame_count(self) -> int:
        """Get the current frame count."""
        return self._frame_count
