from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional

from .base import DatabaseConnector


class PostgreSQLConnector(DatabaseConnector):
    """PostgreSQL database connector."""

    def __init__(self, connection_string: str):
        super().__init__(connection_string)
        self.connection = None

    def connect(self) -> bool:
        try:
            import psycopg2
            import psycopg2.extras
            self.connection = psycopg2.connect(self.connection_string)
            self.connected = True
            self.logger.info("Connected to PostgreSQL")
            return True
        except ImportError:
            self.logger.error("psycopg2 not installed. Run: pip install psycopg2-binary")
            return False
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            return False

    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connected = False

    def execute(self, query: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        try:
            import psycopg2.extras
            cursor = self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

            cursor.execute(query, params)

            if query.strip().upper().startswith("SELECT"):
                results = cursor.fetchall()
                return {"success": True, "data": [dict(r) for r in results], "count": len(results)}
            else:
                self.connection.commit()
                return {"success": True, "affected_rows": cursor.rowcount}

        except Exception as e:
            self.connection.rollback()
            return {"success": False, "error": str(e)}

    def get_schema(self) -> Dict[str, Any]:
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        query = """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
        """

        result = self.execute(query)
        if not result["success"]:
            return result

        schema: Dict[str, List[Dict[str, str]]] = defaultdict(list)
        for row in result["data"]:
            schema[row["table_name"]].append({
                "name": row["column_name"],
                "type": row["data_type"]
            })

        return {"success": True, "tables": dict(schema)}
