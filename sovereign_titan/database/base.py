from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class DatabaseConnector(ABC):
    """Abstract base class for database connectors."""

    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.connected = False
        self.logger = logging.getLogger(f"DB.{self.__class__.__name__}")

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def disconnect(self):
        pass

    @abstractmethod
    def execute(self, query: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_schema(self) -> Dict[str, Any]:
        pass
