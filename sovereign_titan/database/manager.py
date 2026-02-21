from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from .base import DatabaseConnector
from .sqlite import SQLiteConnector
from .postgres import PostgreSQLConnector
from .mongo import MongoDBConnector

if TYPE_CHECKING:
    from sovereign_titan.models import ModelNexus


class DatabaseManager:
    """
    Manages multiple database connections.

    Features:
    - Multiple database support
    - Natural language to SQL
    - Query caching
    - Connection pooling
    """

    def __init__(self, model: Optional[ModelNexus] = None):
        self.connections: Dict[str, DatabaseConnector] = {}
        self.model = model
        self.logger = logging.getLogger("DatabaseManager")
        self.query_cache: Dict[str, Dict] = {}

    def connect(self, name: str, connection_string: str,
                db_type: str = "auto") -> Dict[str, Any]:
        """
        Connect to a database.

        Args:
            name: Connection name for reference
            connection_string: Database connection string
            db_type: 'sqlite', 'postgresql', 'mongodb', or 'auto'
        """
        # Auto-detect type
        if db_type == "auto":
            if connection_string.endswith(".db") or connection_string.endswith(".sqlite"):
                db_type = "sqlite"
            elif connection_string.startswith("postgresql://") or connection_string.startswith("postgres://"):
                db_type = "postgresql"
            elif connection_string.startswith("mongodb://"):
                db_type = "mongodb"
            else:
                return {"success": False, "error": "Could not detect database type"}

        # Create connector
        try:
            if db_type == "sqlite":
                connector = SQLiteConnector(connection_string)
            elif db_type == "postgresql":
                connector = PostgreSQLConnector(connection_string)
            elif db_type == "mongodb":
                connector = MongoDBConnector(connection_string)
            else:
                return {"success": False, "error": f"Unknown database type: {db_type}"}

            if connector.connect():
                self.connections[name] = connector
                return {"success": True, "name": name, "type": db_type}
            else:
                return {"success": False, "error": "Connection failed"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def disconnect(self, name: str) -> bool:
        if name in self.connections:
            self.connections[name].disconnect()
            del self.connections[name]
            return True
        return False

    def query(self, name: str, query: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute a query on a named connection."""
        if name not in self.connections:
            return {"success": False, "error": f"Unknown connection: {name}"}

        return self.connections[name].execute(query, params)

    def natural_query(self, name: str, question: str) -> Dict[str, Any]:
        """
        Convert natural language to database query and execute.

        Example: "What are the top 10 customers by revenue?"
        """
        if name not in self.connections:
            return {"success": False, "error": f"Unknown connection: {name}"}

        if not self.model:
            return {"success": False, "error": "No model available for natural language"}

        # Get schema
        schema = self.connections[name].get_schema()
        if not schema.get("success"):
            return schema

        # Generate query
        connector = self.connections[name]
        db_type = type(connector).__name__.replace("Connector", "").lower()

        if db_type == "mongodb":
            prompt = f"""Convert this question to a MongoDB query.

Collections:
{json.dumps(schema.get('collections', {}), indent=2)}

Question: {question}

Output JSON format:
{{"collection": "name", "operation": "find|count|aggregate", "filter": {{}}, "limit": 10}}"""
        else:
            prompt = f"""Convert this question to a SQL query.

Tables:
{json.dumps(schema.get('tables', {}), indent=2)}

Question: {question}

Output only the SQL query, nothing else."""

        response = self.model.generate(prompt=prompt, temperature=0.1, max_tokens=500)

        # Execute
        try:
            if db_type == "mongodb":
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    query_params = json.loads(json_match.group())
                    query_str = f"{query_params['collection']}.{query_params.get('operation', 'find')}"
                    return self.query(name, query_str, query_params)
            else:
                # Extract SQL
                sql = response.strip()
                if sql.startswith("```"):
                    sql = sql.split("```")[1].strip()
                    if sql.startswith("sql"):
                        sql = sql[3:].strip()

                return self.query(name, sql)
        except Exception as e:
            return {"success": False, "error": str(e), "generated_query": response}

        return {"success": False, "error": "Could not parse generated query"}

    def list_connections(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": name,
                "type": type(conn).__name__,
                "connected": conn.connected
            }
            for name, conn in self.connections.items()
        ]
