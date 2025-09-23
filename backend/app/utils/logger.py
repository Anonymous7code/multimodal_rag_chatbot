"""
Structured logging configuration for the application
"""
import sys
import json
from datetime import datetime
from typing import Any, Dict, Optional
from pathlib import Path
import structlog
from loguru import logger as loguru_logger


class JSONProcessor:
    """Custom processor for JSON formatting"""
    
    def __call__(self, logger: Any, name: str, event_dict: Dict[str, Any]) -> str:
        """Format log record as JSON"""
        # Ensure timestamp is ISO format
        if "timestamp" not in event_dict:
            event_dict["timestamp"] = datetime.utcnow().isoformat()
        
        # Add level and logger name
        event_dict["level"] = name.upper()
        event_dict["logger"] = logger.name if hasattr(logger, 'name') else 'app'
        
        return json.dumps(event_dict, default=str, ensure_ascii=False)


class TextProcessor:
    """Custom processor for text formatting"""
    
    def __call__(self, logger: Any, name: str, event_dict: Dict[str, Any]) -> str:
        """Format log record as readable text"""
        timestamp = event_dict.pop("timestamp", datetime.utcnow().isoformat())
        message = event_dict.pop("event", "")
        level = name.upper()
        
        # Build extra fields string
        extra = ""
        if event_dict:
            extra_parts = []
            for key, value in event_dict.items():
                if key not in ["timestamp", "level", "logger"]:
                    extra_parts.append(f"{key}={value}")
            if extra_parts:
                extra = " | " + " ".join(extra_parts)
        
        return f"{timestamp} | {level:<8} | {message}{extra}"


def setup_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    log_file: Optional[Path] = None
) -> structlog.stdlib.BoundLogger:
    """
    Setup structured logging with configurable format and output
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format type ("json" or "text")
        log_file: Optional file path for logging output
    
    Returns:
        Configured structured logger
    """
    
    # Configure processors based on format
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if log_format.lower() == "json":
        processors.append(JSONProcessor())
    else:
        processors.append(TextProcessor())
    
    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Setup loguru for file output if specified
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        loguru_logger.add(
            str(log_file),
            level=log_level.upper(),
            format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | {name}:{function}:{line} | {message}",
            rotation="100 MB",
            retention="30 days",
            compression="gzip"
        )
    
    # Create and return the main logger
    return structlog.get_logger("multimodal_rag")


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a named logger instance"""
    return structlog.get_logger(name)


# Performance logging utilities
class PerformanceTimer:
    """Context manager for measuring execution time"""
    
    def __init__(self, logger: structlog.stdlib.BoundLogger, operation: str):
        self.logger = logger
        self.operation = operation
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.utcnow()
        self.logger.debug("Operation started", operation=self.operation)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = (datetime.utcnow() - self.start_time).total_seconds()
            if exc_type:
                self.logger.error(
                    "Operation failed",
                    operation=self.operation,
                    duration_seconds=duration,
                    error_type=exc_type.__name__,
                    error_message=str(exc_val)
                )
            else:
                self.logger.info(
                    "Operation completed",
                    operation=self.operation,
                    duration_seconds=duration
                )


# Request correlation ID utilities
import uuid
from contextvars import ContextVar

request_id_context: ContextVar[str] = ContextVar('request_id', default="")

def generate_request_id() -> str:
    """Generate a unique request ID"""
    return str(uuid.uuid4())

def set_request_id(request_id: str) -> None:
    """Set the request ID for the current context"""
    request_id_context.set(request_id)

def get_request_id() -> str:
    """Get the request ID for the current context"""
    return request_id_context.get("")

class RequestLogger:
    """Logger that automatically includes request ID"""
    
    def __init__(self, base_logger: structlog.stdlib.BoundLogger):
        self.base_logger = base_logger
    
    def _add_request_id(self, **kwargs) -> Dict[str, Any]:
        """Add request ID to log context"""
        request_id = get_request_id()
        if request_id:
            kwargs["request_id"] = request_id
        return kwargs
    
    def debug(self, message: str, **kwargs) -> None:
        self.base_logger.debug(message, **self._add_request_id(**kwargs))
    
    def info(self, message: str, **kwargs) -> None:
        self.base_logger.info(message, **self._add_request_id(**kwargs))
    
    def warning(self, message: str, **kwargs) -> None:
        self.base_logger.warning(message, **self._add_request_id(**kwargs))
    
    def error(self, message: str, **kwargs) -> None:
        self.base_logger.error(message, **self._add_request_id(**kwargs))
    
    def critical(self, message: str, **kwargs) -> None:
        self.base_logger.critical(message, **self._add_request_id(**kwargs))
