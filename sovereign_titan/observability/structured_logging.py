from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

try:
    import structlog
    STRUCTLOG_AVAILABLE = True
except ImportError:
    STRUCTLOG_AVAILABLE = False
    structlog = None  # type: ignore[assignment]


class StructuredLogger:
    """
    Structured JSON logging with context propagation.
    """

    def __init__(self, name: str = "sovereign_titan"):
        self.name = name

        if STRUCTLOG_AVAILABLE:
            self._init_structlog()
        else:
            self._init_standard_logging()

    def _init_structlog(self):
        """Initialize structlog."""
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )
        self.logger = structlog.get_logger(self.name)

    def _init_standard_logging(self):
        """Initialize standard logging with JSON format."""
        self.logger = logging.getLogger(self.name)

        # Create JSON formatter
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_data = {
                    "timestamp": datetime.now().isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                }
                if record.exc_info:
                    log_data["exception"] = self.formatException(record.exc_info)
                if hasattr(record, 'extra_data'):
                    log_data.update(record.extra_data)
                return json.dumps(log_data)

        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        self.logger.addHandler(handler)

    def bind(self, **kwargs) -> 'StructuredLogger':
        """Bind context to logger."""
        if STRUCTLOG_AVAILABLE:
            self.logger = self.logger.bind(**kwargs)
        return self

    def info(self, message: str, **kwargs):
        if STRUCTLOG_AVAILABLE:
            self.logger.info(message, **kwargs)
        else:
            self.logger.info(message, extra={'extra_data': kwargs})

    def error(self, message: str, **kwargs):
        if STRUCTLOG_AVAILABLE:
            self.logger.error(message, **kwargs)
        else:
            self.logger.error(message, extra={'extra_data': kwargs})

    def warning(self, message: str, **kwargs):
        if STRUCTLOG_AVAILABLE:
            self.logger.warning(message, **kwargs)
        else:
            self.logger.warning(message, extra={'extra_data': kwargs})

    def debug(self, message: str, **kwargs):
        if STRUCTLOG_AVAILABLE:
            self.logger.debug(message, **kwargs)
        else:
            self.logger.debug(message, extra={'extra_data': kwargs})
