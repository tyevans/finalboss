"""Position and movement components for spatial entities."""

from typing import Optional
from pydantic import Field

from ..core.component import Component


class PositionComponent(Component):
    """Component for entity position in 3D space."""
    
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    # Optional metadata
    world_id: Optional[str] = None
    zone: Optional[str] = None
    
    def distance_to(self, other: "PositionComponent") -> float:
        """Calculate distance to another position."""
        return ((self.x - other.x) ** 2 + 
                (self.y - other.y) ** 2 + 
                (self.z - other.z) ** 2) ** 0.5
    
    def move_to(self, x: float, y: float, z: float) -> None:
        """Move to a new position."""
        self.x = x
        self.y = y
        self.z = z
    
    def translate(self, dx: float, dy: float, dz: float) -> None:
        """Translate position by given amounts."""
        self.x += dx
        self.y += dy
        self.z += dz


class VelocityComponent(Component):
    """Component for entity velocity in 3D space."""
    
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    
    # Physics properties
    max_speed: float = 10.0
    friction: float = 0.0
    
    def set_velocity(self, vx: float, vy: float, vz: float) -> None:
        """Set velocity vector."""
        self.vx = vx
        self.vy = vy
        self.vz = vz
        self._clamp_to_max_speed()
    
    def accelerate(self, ax: float, ay: float, az: float) -> None:
        """Apply acceleration to velocity."""
        self.vx += ax
        self.vy += ay
        self.vz += az
        self._clamp_to_max_speed()
    
    def apply_friction(self, friction: float, delta_time: float) -> None:
        """Apply friction to reduce velocity."""
        reduction = 1.0 - (friction * delta_time)
        if reduction < 0:
            reduction = 0
        self.vx *= reduction
        self.vy *= reduction
        self.vz *= reduction
    
    def _clamp_to_max_speed(self) -> None:
        """Ensure velocity doesn't exceed max speed."""
        speed = (self.vx ** 2 + self.vy ** 2 + self.vz ** 2) ** 0.5
        if speed > self.max_speed:
            factor = self.max_speed / speed
            self.vx *= factor
            self.vy *= factor
            self.vz *= factor
    
    def get_speed(self) -> float:
        """Get current speed (magnitude of velocity)."""
        return (self.vx ** 2 + self.vy ** 2 + self.vz ** 2) ** 0.5