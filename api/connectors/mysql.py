"""
MySQL connector and schema analyzer.
Uses pymysql (pure Python — no C extension needed).
"""
from typing import Any
import pymysql
import pymysql.cursors
from .base import BaseConnector
from core.logger import logger


class MySQLConnector(BaseConnector):
    db_type = "MySQL"

    def __init__(self):
        self._connection = None
        self._database_name: str = ""

    def connect(self, credentials: dict) -> bool:
        """
        credentials: {
            "host": str, "port": int, "database": str,
            "username": str, "password": str
        }
        """
        try:
            self._database_name = credentials.get("database", "")
            logger.info(f"🔌 Connecting to MySQL host={credentials.get('host')} db={self._database_name}")
            self._connection = pymysql.connect(
                host=credentials.get("host", "localhost"),
                port=int(credentials.get("port", 3306)),
                database=self._database_name,
                user=credentials.get("username", ""),
                password=credentials.get("password", ""),
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=10,
            )
            logger.info(f"✅ MySQL connected — database: {self._database_name}")
            return True
        except pymysql.Error as e:
            raise ConnectionError(f"MySQL connection failed: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("🔌 MySQL connection closed.")

    def test_connection(self) -> bool:
        try:
            self._connection.ping(reconnect=False)
            return True
        except Exception:
            return False

    def get_schema(self) -> dict:
        tables = []
        with self._connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            table_rows = cursor.fetchall()
            table_names = [list(r.values())[0] for r in table_rows]

            for table_name in table_names:
                # Get columns
                cursor.execute(
                    """SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY
                       FROM INFORMATION_SCHEMA.COLUMNS
                       WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                       ORDER BY ORDINAL_POSITION""",
                    (self._database_name, table_name),
                )
                cols = cursor.fetchall()
                columns = [
                    {
                        "name": c["COLUMN_NAME"],
                        "type": c["DATA_TYPE"],
                        "nullable": c["IS_NULLABLE"] == "YES",
                        "key": c["COLUMN_KEY"],
                    }
                    for c in cols
                ]
                # Row count
                try:
                    cursor.execute(f"SELECT COUNT(*) as cnt FROM `{table_name}`")
                    row_count = cursor.fetchone()["cnt"]
                except Exception:
                    row_count = None

                tables.append({"name": table_name, "columns": columns, "row_count": row_count})

        return {"db_type": self.db_type, "database": self._database_name, "tables": tables}

    def execute_query(self, query: str, params: Any = None) -> dict:
        self._check_safe_query(query)
        try:
            with self._connection.cursor() as cursor:
                cursor.execute(query, params)
                rows_raw = cursor.fetchmany(100)
                if rows_raw:
                    columns = list(rows_raw[0].keys())
                    rows = [list(r.values()) for r in rows_raw]
                else:
                    columns, rows = [], []
                return {"columns": columns, "rows": rows, "row_count": len(rows)}
        except pymysql.Error as e:
            raise RuntimeError(f"MySQL query error: {str(e)}")
