"""
SQL Server connector and schema analyzer.
Requires ODBC Driver 17 for SQL Server installed on the host.
"""
from typing import Any
import pyodbc
from .base import BaseConnector
from core.logger import logger


class SQLServerConnector(BaseConnector):
    db_type = "SQL Server"

    def __init__(self):
        self._connection = None
        self._database_name: str = ""

    def connect(self, credentials: dict) -> bool:
        """
        credentials: {
            "host": str, "port": int, "database": str,
            "username": str, "password": str,
            "driver": str (optional, defaults to 'ODBC Driver 17 for SQL Server')
        }
        """
        try:
            self._database_name = credentials.get("database", "")
            driver = credentials.get("driver", "ODBC Driver 17 for SQL Server")
            host = credentials.get("host", "localhost")
            port = credentials.get("port", 1433)
            conn_str = (
                f"DRIVER={{{driver}}};"
                f"SERVER={host},{port};"
                f"DATABASE={self._database_name};"
                f"UID={credentials.get('username', '')};"
                f"PWD={credentials.get('password', '')};"
                "Encrypt=yes;TrustServerCertificate=yes;"
                "Connection Timeout=10;"
            )
            logger.info(f"🔌 Connecting to SQL Server host={host} db={self._database_name}")
            self._connection = pyodbc.connect(conn_str)
            logger.info(f"✅ SQL Server connected — database: {self._database_name}")
            return True
        except pyodbc.Error as e:
            raise ConnectionError(f"SQL Server connection failed: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("🔌 SQL Server connection closed.")

    def test_connection(self) -> bool:
        try:
            cursor = self._connection.cursor()
            cursor.execute("SELECT 1")
            return True
        except Exception:
            return False

    def get_schema(self) -> dict:
        tables = []
        cursor = self._connection.cursor()

        cursor.execute("""
            SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_CATALOG = ?
            ORDER BY TABLE_NAME
        """, (self._database_name,))
        table_names = [row[0] for row in cursor.fetchall()]

        for table_name in table_names:
            cursor.execute("""
                SELECT c.COLUMN_NAME, c.DATA_TYPE, c.IS_NULLABLE,
                       CASE WHEN kcu.COLUMN_NAME IS NOT NULL THEN 'PK' ELSE '' END as KEY_TYPE
                FROM INFORMATION_SCHEMA.COLUMNS c
                LEFT JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
                    ON c.TABLE_NAME = kcu.TABLE_NAME AND c.COLUMN_NAME = kcu.COLUMN_NAME
                LEFT JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
                    ON kcu.CONSTRAINT_NAME = tc.CONSTRAINT_NAME AND tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
                WHERE c.TABLE_NAME = ?
                ORDER BY c.ORDINAL_POSITION
            """, (table_name,))
            cols = cursor.fetchall()
            columns = [
                {
                    "name": c[0],
                    "type": c[1],
                    "nullable": c[2] == "YES",
                    "key": c[3] or "",
                }
                for c in cols
            ]
            try:
                cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
                row_count = cursor.fetchone()[0]
            except Exception:
                row_count = None

            tables.append({"name": table_name, "columns": columns, "row_count": row_count})

        return {"db_type": self.db_type, "database": self._database_name, "tables": tables}

    def execute_query(self, query: str, params: Any = None) -> dict:
        self._check_safe_query(query)
        try:
            cursor = self._connection.cursor()
            cursor.execute(query, params or [])
            rows = cursor.fetchmany(100)
            columns = [col[0] for col in cursor.description] if cursor.description else []
            return {
                "columns": columns,
                "rows": [list(r) for r in rows],
                "row_count": len(rows),
            }
        except pyodbc.Error as e:
            raise RuntimeError(f"SQL Server query error: {str(e)}")
