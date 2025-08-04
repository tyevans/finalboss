"""Comprehensive logging configuration for FinalBoss system."""

import structlog
import logging
import sys
from typing import Dict, Any
from datetime import datetime


def configure_logging(
    level: str = "INFO",
    show_timestamps: bool = True,
    show_colors: bool = True,
    include_performance: bool = True
) -> None:
    """Configure structured logging for the entire system."""

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper())
    )

    # Define processors for structured logging
    processors = []

    if show_timestamps:
        processors.append(structlog.processors.TimeStamper(fmt="ISO"))

    processors.extend([
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ])

    # Add performance tracking processor if enabled
    if include_performance:
        processors.append(add_performance_context)

    # Choose renderer based on color preference
    if show_colors and sys.stdout.isatty():
        processors.append(
            structlog.dev.ConsoleRenderer(colors=True)
        )
    else:
        processors.append(
            structlog.processors.JSONRenderer()
        )

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def add_performance_context(logger, method_name, event_dict):
    """Add performance tracking context to log entries."""
    if 'duration_ms' in event_dict or 'entity_count' in event_dict:
        event_dict['performance'] = True
    return event_dict


def get_context_logger(name: str, **context) -> structlog.BoundLogger:
    """Get a logger with pre-bound context."""
    logger = structlog.get_logger(name)
    return logger.bind(**context)


class LoggingMixin:
    """Mixin class to add consistent logging to any class."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._logger = structlog.get_logger(self.__class__.__name__)

    def log_method_entry(self, method_name: str, **kwargs):
        """Log entry into a method with parameters."""
        self._logger.debug(
            f"Entering {method_name}",
            method=method_name,
            **kwargs
        )

    def log_method_exit(self, method_name: str, duration_ms: float = None, **kwargs):
        """Log exit from a method with results."""
        log_data = {"method": method_name, **kwargs}
        if duration_ms is not None:
            log_data["duration_ms"] = duration_ms

        self._logger.debug(f"Exiting {method_name}", **log_data)

    def log_performance(self, operation: str, duration_ms: float, **metrics):
        """Log performance metrics."""
        self._logger.info(
            f"Performance: {operation}",
            operation=operation,
            duration_ms=duration_ms,
            **metrics
        )

    def log_state_change(self, from_state: str, to_state: str, **context):
        """Log state transitions."""
        self._logger.info(
            "State transition",
            from_state=from_state,
            to_state=to_state,
            **context
        )


# Predefined loggers for common system components
def get_system_logger(system_name: str):
    """Get a logger specifically for a system."""
    # Create hierarchical logger name for fine-grained control
    logger_name = f"system.{system_name}"
    return get_context_logger(logger_name, system=system_name)


def get_entity_logger(entity_id: str, entity_name: str = None):
    """Get a logger specifically for an entity."""
    context = {"entity_id": entity_id}
    if entity_name:
        context["entity_name"] = entity_name
    return get_context_logger("entity", **context)


def get_orchestrator_logger():
    """Get a logger for orchestration activities."""
    return get_context_logger("orchestrator")


def get_world_logger():
    """Get a logger for world-level activities."""
    return get_context_logger("world")


def set_system_log_level(system_name: str, level: str) -> None:
    """Set the log level for a specific system logger.
    
    Args:
        system_name: Name of the system (e.g., "MCP.Discovery")
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    logger_name = f"system.{system_name}"
    logger = logging.getLogger(logger_name)
    logger.setLevel(getattr(logging, level.upper()))


def quiet_system_debug(system_name: str) -> None:
    """Convenience function to quiet debug logging for a specific system.
    
    Args:
        system_name: Name of the system (e.g., "MCP.Discovery")
    """
    set_system_log_level(system_name, "INFO")
