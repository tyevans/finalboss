"""Response models for AI decision making."""

from typing import Optional
from pydantic import BaseModel, Field

from ...components.ai import AIState


class AIDecisionResponse(BaseModel):
    """Response model for AI decision making."""

    action: str = Field(description="The action the agent should take")
    new_state: str = Field(description="The new AI state to transition to")
    reasoning: str = Field(description="Explanation of the decision making process")
    confidence: float = Field(description="Confidence level between 0.0 and 1.0", ge=0.0, le=1.0)
    message: Optional[str] = Field(None, description="Message to send if communicating")

    def to_dict(self) -> dict:
        """Convert to dictionary format expected by the system."""
        result = {
            'action': self.action,
            'new_state': AIState(self.new_state),  # Convert string back to enum
            'reasoning': self.reasoning,
            'confidence': self.confidence
        }
        if self.message:
            result['message'] = self.message
        return result
