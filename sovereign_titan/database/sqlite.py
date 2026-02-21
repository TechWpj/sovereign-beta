from __future__ import annotations

from typing import Any, Dict, Optional

from .base import DatabaseConnector


class SQLiteConnector(DatabaseConnector):
    """SQLite database connector."""

    def __init__(self, db_path: str):
        super().__init__(db_path)
        self.db_path = db_path
        self.connection = None

    def connect(self) -> bool:
        try:
            import sqlite3
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row
            self.connected = True
            self.logger.info(f"Connected to SQLite: {self.db_path}")
            return True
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
            cursor = self.connection.cursor()

            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            # Check if it's a SELECT query
            if query.strip().upper().startswith("SELECT"):
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                results = [dict(zip(columns, row)) for row in rows]
                return {"success": True, "data": results, "count": len(results)}
            else:
                self.connection.commit()
                return {"success": True, "affected_rows": cursor.rowcount}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_schema(self) -> Dict[str, Any]:
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]

            schema = {}
            for table in tables:
                cursor.execute(f"PRAGMA table_info({table})")
                columns = [{"name": row[1], "type": row[2]} for row in cursor.fetchall()]
                schema[table] = columns

            return {"success": True, "tables": schema}
        except Exception as e:
            return {"success": False, "error": str(e)}
