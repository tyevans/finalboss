"""Movement and physics systems for spatial simulation."""

import asyncio
import time
from typing import List
from ..core.system import System
from ..core.entity import EntityManager
from ..core.component import ComponentManager
from ..components.position import PositionComponent, VelocityComponent
from ..utils.logging_config import LoggingMixin, get_system_logger

logger = get_system_logger("Movement")


class MovementSystem(System, LoggingMixin):
    """Handles entity movement and physics."""

    def __init__(self, priority: int = 100) -> None:
        super().__init__(priority)
        self.requires(PositionComponent, VelocityComponent)
        self._movement_stats = {
            'entities_moved': 0,
            'total_distance': 0.0,
            'collisions_detected': 0
        }

        logger.info("Movement System initialized", priority=priority)

    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Update positions based on velocities."""
        process_start = time.perf_counter()
        entities = self.get_matching_entities(entity_manager)

        if not entities:
            return

        logger.debug(
            "Processing movement",
            entity_count=len(entities),
            delta_time=delta_time
        )

        entities_moved = 0
        total_distance_moved = 0.0

        for entity in entities:
            position = component_manager.get_component(entity.id, PositionComponent)
            velocity = component_manager.get_component(entity.id, VelocityComponent)

            if position and velocity:
                # Store old position for distance calculation
                old_x, old_y, old_z = position.x, position.y, position.z

                # Update position based on velocity
                position.x += velocity.vx * delta_time
                position.y += velocity.vy * delta_time
                position.z += velocity.vz * delta_time

                # Calculate distance moved
                distance = ((position.x - old_x) ** 2 +
                           (position.y - old_y) ** 2 +
                           (position.z - old_z) ** 2) ** 0.5

                if distance > 0.001:  # Only log meaningful movement
                    entities_moved += 1
                    total_distance_moved += distance

                    logger.debug(
                        "Entity moved",
                        entity_id=str(entity.id),
                        from_pos=(f"{old_x:.2f}", f"{old_y:.2f}", f"{old_z:.2f}"),
                        to_pos=(f"{position.x:.2f}", f"{position.y:.2f}", f"{position.z:.2f}"),
                        distance=f"{distance:.2f}",
                        velocity=(f"{velocity.vx:.2f}", f"{velocity.vy:.2f}", f"{velocity.vz:.2f}")
                    )

                # Apply friction if enabled
                if hasattr(velocity, 'friction') and velocity.friction > 0:
                    velocity.apply_friction(velocity.friction, delta_time)

                    logger.debug(
                        "Friction applied",
                        entity_id=str(entity.id),
                        friction=velocity.friction,
                        new_velocity=(f"{velocity.vx:.2f}", f"{velocity.vy:.2f}", f"{velocity.vz:.2f}")
                    )

        # Update stats
        process_time = (time.perf_counter() - process_start) * 1000
        self._movement_stats.update({
            'entities_moved': entities_moved,
            'total_distance': total_distance_moved,
        })

        if entities_moved > 0:
            logger.info(
                "Movement processing complete",
                entities_moved=entities_moved,
                total_distance=f"{total_distance_moved:.2f}",
                avg_distance=f"{total_distance_moved / entities_moved:.2f}" if entities_moved > 0 else 0,
                processing_time_ms=f"{process_time:.2f}"
            )

    def get_movement_stats(self):
        """Get current movement statistics."""
        return self._movement_stats.copy()


class CollisionSystem(System, LoggingMixin):
    """Handles collision detection and response."""

    def __init__(self, priority: int = 90) -> None:
        super().__init__(priority)
        self.requires(PositionComponent)
        self.collision_radius = 1.0
        self._collision_stats = {
            'collisions_detected': 0,
            'collisions_resolved': 0
        }

        logger.info(
            "Collision System initialized",
            priority=priority,
            collision_radius=self.collision_radius
        )

    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Check for and resolve collisions between entities."""
        entities = self.get_matching_entities(entity_manager)

        if len(entities) < 2:
            return

        logger.debug(
            "Processing collisions",
            entity_count=len(entities),
            collision_radius=self.collision_radius
        )

        collisions_detected = 0
        collisions_resolved = 0

        # Check all pairs of entities
        for i, entity1 in enumerate(entities):
            for entity2 in entities[i + 1:]:
                pos1 = component_manager.get_component(entity1.id, PositionComponent)
                pos2 = component_manager.get_component(entity2.id, PositionComponent)

                if pos1 and pos2:
                    distance = self._calculate_distance(pos1, pos2)

                    if distance < self.collision_radius * 2:
                        collisions_detected += 1

                        logger.debug(
                            "Collision detected",
                            entity1_id=str(entity1.id),
                            entity2_id=str(entity2.id),
                            distance=f"{distance:.2f}",
                            collision_threshold=f"{self.collision_radius * 2:.2f}",
                            entity1_pos=(f"{pos1.x:.2f}", f"{pos1.y:.2f}", f"{pos1.z:.2f}"),
                            entity2_pos=(f"{pos2.x:.2f}", f"{pos2.y:.2f}", f"{pos2.z:.2f}")
                        )

                        # Resolve collision by separating entities
                        if self._resolve_collision(pos1, pos2, distance):
                            collisions_resolved += 1

                            logger.info(
                                "Collision resolved",
                                entity1_id=str(entity1.id),
                                entity2_id=str(entity2.id),
                                separation_applied=True
                            )

        # Update stats
        self._collision_stats.update({
            'collisions_detected': collisions_detected,
            'collisions_resolved': collisions_resolved
        })

        if collisions_detected > 0:
            logger.info(
                "Collision processing complete",
                collisions_detected=collisions_detected,
                collisions_resolved=collisions_resolved,
                resolution_rate=f"{collisions_resolved / collisions_detected * 100:.1f}%" if collisions_detected > 0 else "N/A"
            )

    def _calculate_distance(self, pos1: PositionComponent, pos2: PositionComponent) -> float:
        """Calculate 3D distance between two positions."""
        return ((pos1.x - pos2.x) ** 2 +
                (pos1.y - pos2.y) ** 2 +
                (pos1.z - pos2.z) ** 2) ** 0.5

    def _resolve_collision(self, pos1: PositionComponent, pos2: PositionComponent, distance: float) -> bool:
        """Resolve collision by separating entities."""
        if distance == 0:
            return False

        # Calculate separation vector
        separation_needed = (self.collision_radius * 2) - distance
        separation_factor = separation_needed / (2 * distance)

        dx = pos2.x - pos1.x
        dy = pos2.y - pos1.y
        dz = pos2.z - pos1.z

        # Move entities apart
        pos1.x -= dx * separation_factor
        pos1.y -= dy * separation_factor
        pos1.z -= dz * separation_factor

        pos2.x += dx * separation_factor
        pos2.y += dy * separation_factor
        pos2.z += dz * separation_factor

        return True

    def get_collision_stats(self):
        """Get current collision statistics."""
        return self._collision_stats.copy()
