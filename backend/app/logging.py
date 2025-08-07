"""
Logging configuration using loguru with structured JSON output.
Provides consistent logging across the AI Sourcer application.
"""

import sys
import json
from typing import Dict, Any
from loguru import logger
from .config import settings


def serialize_record(record: Dict[str, Any]) -> str:
    """
    Custom serializer for loguru records to ensure clean JSON output.
    Handles datetime serialization and removes non-serializable fields.
    """
    # Extract key fields for structured logging
    log_entry = {
        "timestamp": record["time"].isoformat(),
        "level": record["level"].name,
        "message": record["message"],
        "module": record["name"],
        "function": record["function"],
        "line": record["line"]
    }
    
    # Add extra fields if present (for contextual logging)
    if "extra" in record and record["extra"]:
        log_entry.update(record["extra"])
    
    # Add exception info if present
    if record.get("exception"):
        log_entry["exception"] = {
            "type": record["exception"].type.__name__ if record["exception"].type else None,
            "value": str(record["exception"].value) if record["exception"].value else None,
            "traceback": record["exception"].traceback if record["exception"].traceback else None
        }
    
    return json.dumps(log_entry, default=str, ensure_ascii=False)


def setup_logger() -> None:
    """
    Configure loguru logger with appropriate sinks and formatting.
    Sets up structured JSON logging for production and readable text for development.
    """
    # Remove default logger
    logger.remove()
    
    # Configure format based on settings
    if settings.log_format.lower() == "json":
        # JSON format for production/cloud environments
        logger.add(
            sys.stdout,
            format=serialize_record,
            level=settings.log_level,
            serialize=True,
            enqueue=True,  # Thread-safe logging
            colorize=False,
            backtrace=True,
            diagnose=True
        )
    else:
        # Human-readable format for development
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                   "<level>{message}</level>",
            level=settings.log_level,
            colorize=True,
            enqueue=True,
            backtrace=True,
            diagnose=True
        )
    
    # Log startup information
    logger.info(
        "app/logging.py: Logger initialized successfully",
        extra={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "log_level": settings.log_level,
            "log_format": settings.log_format,
            "debug_mode": settings.debug
        }
    )


def get_logger():
    """
    Get the configured logger instance.
    Returns the global loguru logger with proper configuration.
    """
    return logger


# Initialize logging on module import
setup_logger()