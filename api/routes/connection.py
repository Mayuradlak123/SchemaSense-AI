"""
Routes for database connection management.
"""
from fastapi import APIRouter, HTTPException
from api.schemas.connection import ConnectRequest, ConnectResponse, DisconnectRequest, DisconnectResponse, SchemaResponse
from api.services import connection_service
from core.logger import logger
router = APIRouter(prefix="/api", tags=["Connection"])


@router.post("/connect", response_model=ConnectResponse)
async def connect(request: ConnectRequest):
    """Connect to a database and analyze its schema."""
    try:
        result = connection_service.connect_database(request)
        return result
    except ConnectionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception(f"Unexpected connect error: {e}")
        raise HTTPException(status_code=500, detail=f"Connection failed: {str(e)}")


@router.post("/disconnect", response_model=DisconnectResponse)
async def disconnect(request: DisconnectRequest):
    """Disconnect from a database and destroy the session."""
    try:
        from api.services.agent_service import clear_session_memory
        clear_session_memory(request.session_id)
        result = connection_service.disconnect_database(request.session_id)
        return result
    except Exception as e:
        logger.exception(f"Disconnect error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schema/{session_id}", response_model=SchemaResponse)
async def get_schema(session_id: str):
    """Retrieve the full schema for an active session."""
    try:
        return connection_service.get_schema(session_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
