"""Position and movement components for spatial simulation."""

from typing import Tuple, Optional
import numpy as np
from ..core.component import Component


class PositionComponent(Component):
    """Represents an entity's position in 2D or 3D space."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    @property
    def position_2d(self) -> Tuple[float, float]:
        """Get position as a 2D tuple."""
        return (self.x, self.y)

    @property
    def position_3d(self) -> Tuple[float, float, float]:
        """Get position as a 3D tuple."""
        return (self.x, self.y, self.z)

    def distance_to(self, other: 'PositionComponent') -> float:
        """Calculate distance to another position."""
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return np.sqrt(dx*dx + dy*dy + dz*dz)

    def move_towards(self, target: 'PositionComponent', distance: float) -> None:
        """Move towards a target position by a given distance."""
        current_distance = self.distance_to(target)
        if current_distance > 0:
            ratio = min(distance / current_distance, 1.0)
            self.x += (target.x - self.x) * ratio
            self.y += (target.y - self.y) * ratio
            self.z += (target.z - self.z) * ratio


class VelocityComponent(Component):
    """Represents an entity's velocity and movement properties."""

    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    max_speed: float = 10.0
    acceleration: float = 5.0

    @property
    def velocity_2d(self) -> Tuple[float, float]:
        """Get velocity as a 2D tuple."""
        return (self.vx, self.vy)

    @property
    def velocity_3d(self) -> Tuple[float, float, float]:
        """Get velocity as a 3D tuple."""
        return (self.vx, self.vy, self.vz)

    @property
    def speed(self) -> float:
        """Get current speed (magnitude of velocity)."""
        return np.sqrt(self.vx*self.vx + self.vy*self.vy + self.vz*self.vz)

    def apply_force(self, fx: float, fy: float, fz: float = 0.0, delta_time: float = 1.0) -> None:
        """Apply a force to change velocity."""
        self.vx += fx * delta_time
        self.vy += fy * delta_time
        self.vz += fz * delta_time

        # Apply speed limit
        current_speed = self.speed
        if current_speed > self.max_speed:
            ratio = self.max_speed / current_speed
            self.vx *= ratio
            self.vy *= ratio
            self.vz *= ratio

    def apply_friction(self, friction: float, delta_time: float) -> None:
        """Apply friction to slow down the entity."""
        friction_factor = max(0.0, 1.0 - friction * delta_time)
        self.vx *= friction_factor
        self.vy *= friction_factor
        self.vz *= friction_factor
