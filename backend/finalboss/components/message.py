"""Message component for agent communication."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import UUID
from pydantic import Field, BaseModel

from ..core.component import Component


class Message(BaseModel):
    """A message in the agent's communication system."""
    sender: str  # "user", "system", "agent", etc.
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MessageComponent(Component):
    """Component for handling agent messages and communication."""
    
    # Message queues
    inbox: List[Message] = Field(default_factory=list)
    outbox: List[Message] = Field(default_factory=list)
    
    # Message history
    message_history: List[Message] = Field(default_factory=list)
    max_history_size: int = 100
    
    # Configuration
    max_inbox_size: int = 50
    max_outbox_size: int = 50
    
    def add_message(self, sender: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a message to the inbox."""
        message = Message(
            sender=sender,
            content=content,
            metadata=metadata or {}
        )
        
        self.inbox.append(message)
        
        # Trim inbox if too large
        if len(self.inbox) > self.max_inbox_size:
            self.inbox = self.inbox[-self.max_inbox_size:]
    
    def send_message(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a message to the outbox."""
        message = Message(
            sender="agent",
            content=content,
            metadata=metadata or {}
        )
        
        self.outbox.append(message)
        
        # Trim outbox if too large
        if len(self.outbox) > self.max_outbox_size:
            self.outbox = self.outbox[-self.max_outbox_size:]
    
    def get_next_message(self) -> Optional[Message]:
        """Get the next message from the inbox."""
        if self.inbox:
            message = self.inbox.pop(0)
            # Add to history
            self.message_history.append(message)
            if len(self.message_history) > self.max_history_size:
                self.message_history = self.message_history[-self.max_history_size:]
            return message
        return None
    
    def clear_inbox(self) -> None:
        """Clear all messages from the inbox."""
        self.inbox.clear()
    
    def clear_outbox(self) -> None:
        """Clear all messages from the outbox."""
        self.outbox.clear()
    
    def has_messages(self) -> bool:
        """Check if there are messages in the inbox."""
        return len(self.inbox) > 0