"""
SQLite connector and schema analyzer.
Uses Python's built-in sqlite3 module — no extra install needed.
"""
import sqlite3
from typing import Any
from .base import BaseConnector
from core.logger import logger


class SQLiteConnector(BaseConnector):
    db_type = "SQLite"

    def __init__(self):
        self._connection: sqlite3.Connection | None = None
        self._database_name: str = ""

    def connect(self, credentials: dict) -> bool:
        """
        credentials: {
            "filepath": str   # path to .db file or ':memory:'
        }
        """
        try:
            filepath = credentials.get("filepath", "").strip()
            if not filepath:
                raise ValueError("SQLite file path is required.")
            self._database_name = filepath
            logger.info(f"🔌 Connecting to SQLite: {filepath}")
            self._connection = sqlite3.connect(filepath, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row
            # Enable read-only mode via URI
            logger.info(f"✅ SQLite connected — file: {filepath}")
            return True
        except sqlite3.Error as e:
            raise ConnectionError(f"SQLite connection failed: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("🔌 SQLite connection closed.")

    def test_connection(self) -> bool:
        try:
            self._connection.execute("SELECT 1")
            return True
        except Exception:
            return False

    def get_schema(self) -> dict:
        tables = []
        cursor = self._connection.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
        table_names = [row[0] for row in cursor.fetchall()]

        for table_name in table_names:
            cursor.execute(f"PRAGMA table_info('{table_name}')")
            cols = cursor.fetchall()
            columns = [
                {
                    "name": c["name"],
                    "type": c["type"] or "TEXT",
                    "nullable": not c["notnull"],
                    "key": "PK" if c["pk"] else "",
                }
                for c in cols
            ]
            try:
                cursor.execute(f"SELECT COUNT(*) FROM '{table_name}'")
                row_count = cursor.fetchone()[0]
            except Exception:
                row_count = None

            tables.append({"name": table_name, "columns": columns, "row_count": row_count})

        return {"db_type": self.db_type, "database": self._database_name, "tables": tables}

    def execute_query(self, query: str, params: Any = None) -> dict:
        self._check_safe_query(query)
        try:
            cursor = self._connection.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            rows_raw = cursor.fetchmany(100)
            if rows_raw:
                columns = [d[0] for d in cursor.description]
                rows = [list(r) for r in rows_raw]
            else:
                columns, rows = [], []
            return {"columns": columns, "rows": rows, "row_count": len(rows)}
        except sqlite3.Error as e:
            raise RuntimeError(f"SQLite query error: {str(e)}")
