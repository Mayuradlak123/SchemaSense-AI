"""
Routes for the AI agent chat interface.
"""
from fastapi import APIRouter, HTTPException
from api.schemas.agent import ChatRequest, ChatResponse, HistoryResponse
from api.services import agent_service
from core.logger import logger
router = APIRouter(prefix="/api/agent", tags=["Agent"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a natural language message to the AI agent.
    The agent generates a DB query, executes it, and returns results.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    result = agent_service.chat(request)
    if not result.success and result.error:
        logger.warning(f"Agent chat error: {result.error}")
    return result


@router.get("/history/{session_id}", response_model=HistoryResponse)
async def get_history(session_id: str):
    """Retrieve conversation history for a session."""
    return agent_service.get_history(session_id)
