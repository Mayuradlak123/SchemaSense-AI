"""
Abstract base connector that all database connectors must implement.
"""
from abc import ABC, abstractmethod
from typing import Any


class BaseConnector(ABC):
    """Abstract base class for all database connectors."""

    db_type: str = "base"

    @abstractmethod
    def connect(self, credentials: dict) -> bool:
        """
        Establish a connection to the database.
        Returns True on success, raises Exception on failure.
        """
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Close the database connection."""
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """Ping the database to verify the connection is alive."""
        pass

    @abstractmethod
    def get_schema(self) -> dict:
        """
        Extract full schema information.
        Returns a dict with structure:
        {
            "db_type": str,
            "database": str,
            "tables": [
                {
                    "name": str,
                    "columns": [
                        {"name": str, "type": str, "nullable": bool, "key": str}
                    ],
                    "row_count": int | None
                }
            ]
        }
        For MongoDB, 'tables' becomes 'collections' with 'fields' instead of 'columns'.
        """
        pass

    @abstractmethod
    def execute_query(self, query: str, params: Any = None) -> dict:
        """
        Execute a read query and return results.
        Returns: {"columns": [...], "rows": [...], "row_count": int}
        Raises: ValueError for destructive queries.
        """
        pass

    def _check_safe_query(self, query: str) -> None:
        """Reject any destructive SQL operations."""
        dangerous = ["DROP", "DELETE", "TRUNCATE", "ALTER", "UPDATE", "INSERT", "REPLACE"]
        upper = query.strip().upper()
        for keyword in dangerous:
            if upper.startswith(keyword) or f" {keyword} " in upper:
                raise ValueError(
                    f"⛔ Destructive operation '{keyword}' is not allowed. "
                    "SchemaSense AI only allows read-only queries."
                )
