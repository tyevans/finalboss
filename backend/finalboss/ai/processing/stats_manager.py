"""Processing statistics management for AI system."""

from typing import Dict, Any
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.StatsManager")


class ProcessingStatsManager:
    """Manages processing statistics for the AI system."""
    
    def __init__(self):
        """Initialize processing statistics."""
        self._stats = {
            'agents_processed': 0,
            'decisions_made': 0,
            'llm_calls': 0,
            'total_processing_time': 0.0
        }
        
    def update_stats(self, agents_processed: int, decisions_made: int, total_time: float):
        """Update processing statistics."""
        self._stats.update({
            'agents_processed': agents_processed,
            'decisions_made': decisions_made,
            'total_processing_time': total_time
        })
        
    def get_stats(self) -> Dict[str, Any]:
        """Get current processing statistics."""
        return self._stats.copy()
        
    def increment_llm_calls(self):
        """Increment LLM call counter."""
        self._stats['llm_calls'] += 1
