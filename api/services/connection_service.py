"""
Connection service — orchestrates DB connections, schema extraction, and session lifecycle.
"""
from api.connectors import manager
from api.schemas.connection import ConnectRequest, ConnectResponse, SchemaResponse, DisconnectResponse
from core.logger import logger


def connect_database(request: ConnectRequest) -> ConnectResponse:
    """
    1. Create session (connects to DB, encrypts credentials)
    2. Extract full schema
    3. Cache schema in session
    4. Return session_id + schema
    """
    db_type = request.db_type.value
    credentials = request.credentials

    logger.info(f"🔌 Connection request for db_type={db_type}")
    # This raises ConnectionError on failure — propagate up to router
    session_id, connector = manager.create_session(db_type, credentials)

    schema_raw = connector.get_schema()
    manager.cache_schema(session_id, schema_raw)

    schema = SchemaResponse(
        db_type=schema_raw.get("db_type", db_type),
        database=schema_raw.get("database", ""),
        tables=schema_raw.get("tables", []),
    )

    logger.info(f"✅ Connected session={session_id}, tables={len(schema.tables)}")
    return ConnectResponse(
        success=True,
        session_id=session_id,
        message=f"Successfully connected to {schema.db_type} — {schema.database}",
        db_type=schema.db_type,
        database=schema.database,
        schema=schema,
    )


def disconnect_database(session_id: str) -> DisconnectResponse:
    """Destroy session and close DB connection."""
    manager.destroy_session(session_id)
    return DisconnectResponse(
        success=True,
        message=f"Session {session_id} disconnected successfully.",
    )


def get_schema(session_id: str) -> SchemaResponse:
    """Return cached schema or re-fetch if not cached."""
    cached = manager.get_cached_schema(session_id)
    if cached:
        return SchemaResponse(
            db_type=cached.get("db_type", ""),
            database=cached.get("database", ""),
            tables=cached.get("tables", []),
        )
    connector = manager.get_connector(session_id)
    schema_raw = connector.get_schema()
    manager.cache_schema(session_id, schema_raw)
    return SchemaResponse(
        db_type=schema_raw.get("db_type", ""),
        database=schema_raw.get("database", ""),
        tables=schema_raw.get("tables", []),
    )
