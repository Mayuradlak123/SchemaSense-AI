"""
PostgreSQL connector and schema analyzer.
Uses psycopg2-binary (precompiled — no pg_config needed).
"""
from typing import Any
import psycopg2
import psycopg2.extras
from .base import BaseConnector
from core.logger import logger


class PostgreSQLConnector(BaseConnector):
    db_type = "PostgreSQL"

    def __init__(self):
        self._connection = None
        self._database_name: str = ""

    def connect(self, credentials: dict) -> bool:
        """
        credentials: {
            "host": str, "port": int, "database": str,
            "username": str, "password": str, "sslmode": str (optional)
        }
        """
        try:
            self._database_name = credentials.get("database", "")
            logger.info(f"🔌 Connecting to PostgreSQL host={credentials.get('host')} db={self._database_name}")
            self._connection = psycopg2.connect(
                host=credentials.get("host", "localhost"),
                port=int(credentials.get("port", 5432)),
                dbname=self._database_name,
                user=credentials.get("username", ""),
                password=credentials.get("password", ""),
                sslmode=credentials.get("sslmode", "prefer"),
                connect_timeout=10,
            )
            self._connection.set_session(readonly=True, autocommit=True)
            logger.info(f"✅ PostgreSQL connected — database: {self._database_name}")
            return True
        except psycopg2.Error as e:
            raise ConnectionError(f"PostgreSQL connection failed: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("🔌 PostgreSQL connection closed.")

    def test_connection(self) -> bool:
        try:
            with self._connection.cursor() as cur:
                cur.execute("SELECT 1")
            return True
        except Exception:
            return False

    def get_schema(self) -> dict:
        tables = []
        with self._connection.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            # Get all user tables (exclude pg_catalog / information_schema)
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            table_names = [row["table_name"] for row in cur.fetchall()]

            for table_name in table_names:
                cur.execute("""
                    SELECT column_name, data_type, is_nullable,
                           CASE WHEN column_name IN (
                               SELECT kcu.column_name FROM information_schema.key_column_usage kcu
                               JOIN information_schema.table_constraints tc
                               ON kcu.constraint_name = tc.constraint_name
                               WHERE tc.table_name = %s AND tc.constraint_type = 'PRIMARY KEY'
                           ) THEN 'PK' ELSE '' END as key_type
                    FROM information_schema.columns
                    WHERE table_name = %s AND table_schema = 'public'
                    ORDER BY ordinal_position
                """, (table_name, table_name))
                cols = cur.fetchall()
                columns = [
                    {
                        "name": c["column_name"],
                        "type": c["data_type"],
                        "nullable": c["is_nullable"] == "YES",
                        "key": c["key_type"],
                    }
                    for c in cols
                ]
                try:
                    cur.execute(f'SELECT COUNT(*) FROM "{table_name}"')
                    row_count = cur.fetchone()[0]
                except Exception:
                    row_count = None

                tables.append({"name": table_name, "columns": columns, "row_count": row_count})

        return {"db_type": self.db_type, "database": self._database_name, "tables": tables}

    def execute_query(self, query: str, params: Any = None) -> dict:
        self._check_safe_query(query)
        try:
            with self._connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                rows_raw = cur.fetchmany(100)
                if rows_raw:
                    columns = list(rows_raw[0].keys())
                    rows = [list(r.values()) for r in rows_raw]
                else:
                    columns, rows = [], []
                return {"columns": columns, "rows": rows, "row_count": len(rows)}
        except psycopg2.Error as e:
            raise RuntimeError(f"PostgreSQL query error: {str(e)}")
