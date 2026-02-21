"""
MongoDB connector and schema analyzer.
Uses pymongo. Schema is inferred by sampling documents from each collection.
"""
from typing import Any
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from .base import BaseConnector
from core.logger import logger


class MongoDBConnector(BaseConnector):
    db_type = "MongoDB"

    def __init__(self):
        self._client: MongoClient | None = None
        self._db = None
        self._database_name: str = ""

    def connect(self, credentials: dict) -> bool:
        """
        credentials: {
            "uri": str,            # full connection string
            "database": str        # database name to use
        }
        """
        try:
            uri = credentials.get("uri", "")
            self._database_name = credentials.get("database", "")
            if not uri:
                raise ValueError("MongoDB URI is required.")

            logger.info(f"🔌 Connecting to MongoDB... db='{self._database_name}'")
            self._client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            # Force connection
            self._client.admin.command("ping")
            self._db = self._client[self._database_name] if self._database_name else self._client.get_default_database()
            self._database_name = self._db.name
            logger.info(f"✅ MongoDB connected — database: {self._database_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            raise ConnectionError(f"MongoDB connection failed: {str(e)}")
        except Exception as e:
            raise ConnectionError(f"MongoDB error: {str(e)}")

    def disconnect(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
            self._db = None
            logger.info("🔌 MongoDB connection closed.")

    def test_connection(self) -> bool:
        try:
            self._client.admin.command("ping")
            return True
        except Exception:
            return False

    def get_schema(self) -> dict:
        """Sample up to 200 docs per collection to infer field types."""
        collections = []
        for col_name in self._db.list_collection_names():
            sample_docs = list(self._db[col_name].find().limit(200))
            fields = self._infer_fields(sample_docs)
            count = self._db[col_name].estimated_document_count()
            collections.append({
                "name": col_name,
                "fields": fields,
                "document_count": count,
            })

        return {
            "db_type": self.db_type,
            "database": self._database_name,
            "tables": collections,  # unified key across all connectors
        }

    def execute_query(self, query: str, params: Any = None) -> dict:
        """
        For MongoDB, query is a JSON string like:
        {"collection": "users", "operation": "find", "query": {...}, "options": {"limit": 10}}
        or for aggregate: {"collection": "users", "operation": "aggregate", "pipeline": [...]}
        """
        import json
        try:
            q = json.loads(query)
            col_name = q.get("collection")
            operation = q.get("operation", "find")
            collection = self._db[col_name]

            if operation == "find":
                filter_q = q.get("query", {})
                options = q.get("options", {})
                limit = options.get("limit", 100)
                cursor = collection.find(filter_q).limit(limit)
                docs = list(cursor)
                # Convert ObjectId to string
                for doc in docs:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                return {
                    "columns": list(docs[0].keys()) if docs else [],
                    "rows": [list(d.values()) for d in docs],
                    "row_count": len(docs),
                    "raw_docs": docs,
                }
            elif operation == "aggregate":
                pipeline = q.get("pipeline", [])
                docs = list(collection.aggregate(pipeline))
                for doc in docs:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                return {
                    "columns": list(docs[0].keys()) if docs else [],
                    "rows": [list(d.values()) for d in docs],
                    "row_count": len(docs),
                    "raw_docs": docs,
                }
            elif operation == "countDocuments":
                filter_q = q.get("query", {})
                count = collection.count_documents(filter_q)
                return {"columns": ["count"], "rows": [[count]], "row_count": 1}
            else:
                raise ValueError(f"Unsupported operation: {operation}")
        except json.JSONDecodeError:
            raise ValueError("MongoDB query must be valid JSON.")
        except Exception as e:
            raise RuntimeError(f"MongoDB query error: {str(e)}")

    def _infer_fields(self, docs: list) -> list:
        """Infer field names and types from a sample of documents."""
        fields_map: dict[str, set] = {}
        for doc in docs:
            for key, value in doc.items():
                type_name = type(value).__name__
                if key not in fields_map:
                    fields_map[key] = set()
                fields_map[key].add(type_name)

        return [
            {"name": k, "type": " | ".join(sorted(v)), "nullable": True, "key": "PK" if k == "_id" else ""}
            for k, v in fields_map.items()
        ]
