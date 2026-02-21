"""
In-memory session manager for database connections.
Credentials are stored encrypted using Fernet — never in plaintext.
"""
import uuid
from datetime import datetime
from typing import Optional
from api.core.encryption import encrypt_credentials, decrypt_credentials
from api.connectors.base import BaseConnector
from core.logger import logger

# ─────────────────────────────────────────────────────────────
# In-process memory store (no DB, no file, no Redis)
# ─────────────────────────────────────────────────────────────
_sessions: dict[str, dict] = {}


def _get_connector_class(db_type: str) -> type:
    """Return the matching connector class for a db_type string."""
    from api.connectors.mongodb import MongoDBConnector
    from api.connectors.mysql import MySQLConnector
    from api.connectors.postgresql import PostgreSQLConnector
    from api.connectors.sqlserver import SQLServerConnector
    from api.connectors.sqlite import SQLiteConnector

    mapping = {
        "mongodb": MongoDBConnector,
        "mysql": MySQLConnector,
        "postgresql": PostgreSQLConnector,
        "postgres": PostgreSQLConnector,
        "sqlserver": SQLServerConnector,
        "mssql": SQLServerConnector,
        "sqlite": SQLiteConnector,
    }
    key = db_type.lower().replace(" ", "").replace("_", "").replace("-", "")
    cls = mapping.get(key)
    if not cls:
        raise ValueError(f"Unsupported database type: '{db_type}'. Choose from: MongoDB, MySQL, PostgreSQL, SQL Server, SQLite")
    return cls


def create_session(db_type: str, credentials: dict) -> tuple[str, BaseConnector]:
    """
    Create a new session:
      1. Instantiate the appropriate connector
      2. Call connect()
      3. Encrypt credentials and store in memory
    Returns (session_id, connector_instance)
    """
    connector_cls = _get_connector_class(db_type)
    connector = connector_cls()
    connector.connect(credentials)  # raises on failure

    session_id = str(uuid.uuid4())
    _sessions[session_id] = {
        "db_type": db_type,
        "encrypted_credentials": encrypt_credentials(credentials),
        "connector": connector,  # live connection object
        "created_at": datetime.utcnow().isoformat(),
        "schema_cache": None,
    }
    logger.info(f"✅ Session created: {session_id} [{db_type}]")
    return session_id, connector


def get_connector(session_id: str) -> BaseConnector:
    """Retrieve the live connector for a session."""
    session = _sessions.get(session_id)
    if not session:
        raise KeyError(f"Session '{session_id}' not found or has expired.")
    return session["connector"]


def get_session_info(session_id: str) -> dict:
    """Return non-sensitive session metadata."""
    session = _sessions.get(session_id)
    if not session:
        raise KeyError(f"Session '{session_id}' not found.")
    return {
        "session_id": session_id,
        "db_type": session["db_type"],
        "created_at": session["created_at"],
    }


def cache_schema(session_id: str, schema: dict) -> None:
    """Cache the extracted schema in the session to avoid re-querying."""
    if session_id in _sessions:
        _sessions[session_id]["schema_cache"] = schema


def get_cached_schema(session_id: str) -> Optional[dict]:
    """Get cached schema if available."""
    session = _sessions.get(session_id)
    if not session:
        return None
    return session.get("schema_cache")


def destroy_session(session_id: str) -> None:
    """Disconnect and remove a session from memory."""
    session = _sessions.pop(session_id, None)
    if session:
        try:
            session["connector"].disconnect()
        except Exception as e:
            logger.warning(f"Error during disconnect for session {session_id}: {e}")
        logger.info(f"🗑️  Session destroyed: {session_id}")


def get_all_sessions() -> list[dict]:
    """Return metadata for all active sessions (admin use)."""
    return [
        {"session_id": sid, "db_type": s["db_type"], "created_at": s["created_at"]}
        for sid, s in _sessions.items()
    ]
