from __future__ import annotations

from typing import Any, Dict, Optional

from .base import DatabaseConnector


class MongoDBConnector(DatabaseConnector):
    """MongoDB database connector."""

    def __init__(self, connection_string: str, database: str = "titan"):
        super().__init__(connection_string)
        self.database_name = database
        self.client = None
        self.db = None

    def connect(self) -> bool:
        try:
            from pymongo import MongoClient
            self.client = MongoClient(self.connection_string)
            self.db = self.client[self.database_name]
            # Test connection
            self.client.server_info()
            self.connected = True
            self.logger.info(f"Connected to MongoDB: {self.database_name}")
            return True
        except ImportError:
            self.logger.error("pymongo not installed. Run: pip install pymongo")
            return False
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            return False

    def disconnect(self):
        if self.client:
            self.client.close()
            self.connected = False

    def execute(self, query: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Execute MongoDB operations.

        Query format: "collection.operation" (e.g., "users.find", "products.insert")
        """
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        try:
            parts = query.split(".")
            if len(parts) < 2:
                return {"success": False, "error": "Invalid query format. Use: collection.operation"}

            collection_name = parts[0]
            operation = parts[1]
            collection = self.db[collection_name]
            params = params or {}

            if operation == "find":
                cursor = collection.find(params.get("filter", {}))
                if params.get("limit"):
                    cursor = cursor.limit(params["limit"])
                results = list(cursor)
                # Convert ObjectId to string
                for r in results:
                    if "_id" in r:
                        r["_id"] = str(r["_id"])
                return {"success": True, "data": results, "count": len(results)}

            elif operation == "insert":
                doc = params.get("document", params)
                result = collection.insert_one(doc)
                return {"success": True, "inserted_id": str(result.inserted_id)}

            elif operation == "update":
                result = collection.update_many(
                    params.get("filter", {}),
                    {"$set": params.get("update", {})}
                )
                return {"success": True, "modified_count": result.modified_count}

            elif operation == "delete":
                result = collection.delete_many(params.get("filter", {}))
                return {"success": True, "deleted_count": result.deleted_count}

            elif operation == "count":
                count = collection.count_documents(params.get("filter", {}))
                return {"success": True, "count": count}

            else:
                return {"success": False, "error": f"Unknown operation: {operation}"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_schema(self) -> Dict[str, Any]:
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        try:
            collections = self.db.list_collection_names()
            schema = {}

            for coll_name in collections:
                # Sample document to infer schema
                sample = self.db[coll_name].find_one()
                if sample:
                    schema[coll_name] = [
                        {"name": k, "type": type(v).__name__}
                        for k, v in sample.items()
                    ]
                else:
                    schema[coll_name] = []

            return {"success": True, "collections": schema}
        except Exception as e:
            return {"success": False, "error": str(e)}
