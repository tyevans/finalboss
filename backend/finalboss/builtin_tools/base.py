"""Base class for built-in tools."""

from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
from pydantic import BaseModel, Field


class BuiltinToolSchema(BaseModel):
    """Schema for a built-in tool."""
    name: str
    description: str
    parameters: Dict[str, Any]
    category: str = "builtin"
    server_name: str = "builtin"  # Virtual server for built-in tools


class BuiltinTool(ABC):
    """Base class for all built-in tools."""
    
    name: str
    description: str
    parameters: Dict[str, Any]
    category: str = "builtin"
    
    @classmethod
    @abstractmethod
    async def execute(cls, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given parameters.
        
        Args:
            **kwargs: Tool parameters
            
        Returns:
            Tool execution result
        """
        pass
    
    @classmethod
    def get_schema(cls) -> BuiltinToolSchema:
        """Get the tool schema for registration."""
        return BuiltinToolSchema(
            name=cls.name,
            description=cls.description,
            parameters=cls.parameters,
            category=getattr(cls, 'category', 'builtin')
        )
    
    @classmethod
    def validate_parameters(cls, parameters: Dict[str, Any]) -> bool:
        """Validate tool parameters.
        
        Args:
            parameters: Parameters to validate
            
        Returns:
            True if parameters are valid
        """
        # Basic validation - can be extended by subclasses
        required = cls.parameters.get("required", [])
        for param in required:
            if param not in parameters:
                return False
        return True