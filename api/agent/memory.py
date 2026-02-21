"""
LangGraph-powered agent memory.
Stores per-session conversation history in memory (not persisted anywhere).
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# In-memory conversation store: session_id → list of {"role": ..., "content": ...}
_conversations: dict[str, list[dict]] = {}


def get_history(session_id: str) -> list[dict]:
    """Return the conversation history for a session."""
    return _conversations.get(session_id, [])


def add_message(session_id: str, role: str, content: str) -> None:
    """Append a message to the session's history."""
    if session_id not in _conversations:
        _conversations[session_id] = []
    _conversations[session_id].append({"role": role, "content": content})


def clear_history(session_id: str) -> None:
    """Clear conversation history when session is destroyed."""
    _conversations.pop(session_id, None)
    logger.info(f"🗑️  Conversation cleared for session: {session_id}")


def get_history_window(session_id: str, max_messages: int = 10) -> list[dict]:
    """
    Return the last N messages for context injection.
    We cap history to keep the Groq context window manageable.
    """
    history = _conversations.get(session_id, [])
    return history[-max_messages:] if len(history) > max_messages else history
