"""
Agent service — the brain of SchemaSense AI.
"""
import re
from typing import Optional
from api.connectors import manager
from api.core.llm_service import get_llm_service
from api.agent.memory import get_history_window, add_message, clear_history
from api.schemas.agent import ChatRequest, ChatResponse, QueryResult, HistoryMessage, HistoryResponse
from core.logger import logger

SQL_DB_TYPES = {"mysql", "postgresql", "postgres", "sqlserver", "mssql", "sqlite"}
MONGO_DB_TYPES = {"mongodb", "mongo"}


def _format_schema_for_prompt(schema: dict) -> str:
    """Convert schema dict into a clean text representation for LLM."""
    lines = [f"Database: {schema.get('database', 'unknown')} ({schema.get('db_type', '')})"]
    tables = schema.get("tables", [])

    for table in tables:
        name = table.get("name", "unknown")
        # MongoDB uses 'fields', SQL uses 'columns'
        cols = table.get("columns") or table.get("fields") or []
        count = table.get("row_count") or table.get("document_count", "")
        count_str = f" [{count} rows]" if count else ""
        lines.append(f"\nTable/Collection: {name}{count_str}")
        for col in cols:
            key_tag = f" [{col.get('key', '')}]" if col.get("key") else ""
            nullable = "" if col.get("nullable", True) else " NOT NULL"
            lines.append(f"  - {col.get('name', '')}: {col.get('type', '')}{nullable}{key_tag}")

    return "\n".join(lines)


def _extract_query_and_explanation(llm_response: str) -> tuple[str, str]:
    """
    Parse LLM response to separate the query and explanation.
    Expected format: <query>\nEXPLANATION: <explanation>
    """
    explanation = ""
    query = llm_response.strip()

    if "EXPLANATION:" in query:
        parts = query.split("EXPLANATION:", 1)
        query = parts[0].strip()
        explanation = parts[1].strip()

    # Strip markdown code fences if present
    query = re.sub(r"```[\w]*\n?", "", query).strip()
    query = re.sub(r"```", "", query).strip()

    return query, explanation


def chat(request: ChatRequest) -> ChatResponse:
    """Main agent entry point: takes user message, returns AI-generated query + results."""
    session_id = request.session_id
    user_message = request.message

    try:
        # 1. Validate session
        connector = manager.get_connector(session_id)
        session_info = manager.get_session_info(session_id)
        db_type = session_info["db_type"].lower().replace(" ", "")

        # 2. Get schema (from cache)
        schema = manager.get_cached_schema(session_id) or connector.get_schema()
        schema_text = _format_schema_for_prompt(schema)

        # 3. Get conversation history
        history = get_history_window(session_id, max_messages=10)

        # 4. Generate query via Groq
        llm = get_llm_service()

        if db_type in MONGO_DB_TYPES:
            llm_response = llm.generate_mongo_query(schema_text, user_message, history)
            query_type = "mongodb"
        elif db_type in SQL_DB_TYPES:
            llm_response = llm.generate_sql_query(
                session_info["db_type"], schema_text, user_message, history
            )
            query_type = "sql"
        else:
            llm_response = llm.generate_general_response(
                session_info["db_type"], schema_text, user_message, history
            )
            query_type = "general"

        generated_query, explanation = _extract_query_and_explanation(llm_response)

        # 5. Execute query
        result_data = None
        execution_error = None
        if query_type in ("sql", "mongodb") and generated_query:
            try:
                raw = connector.execute_query(generated_query)
                result_data = QueryResult(
                    columns=raw.get("columns", []),
                    rows=raw.get("rows", []),
                    row_count=raw.get("row_count", 0),
                )
            except Exception as exec_err:
                execution_error = str(exec_err)
                logger.warning(f"Query execution failed: {exec_err}")

        # 6. Build AI response message
        ai_response_parts = []
        if generated_query:
            ai_response_parts.append(f"**Generated Query:**\n```\n{generated_query}\n```")
        if explanation:
            ai_response_parts.append(f"**Explanation:** {explanation}")
        if result_data:
            ai_response_parts.append(f"**Results:** {result_data.row_count} row(s) returned.")
        if execution_error:
            ai_response_parts.append(f"**Execution Error:** {execution_error}")
        if query_type == "general":
            ai_response_parts = [llm_response]

        ai_response = "\n\n".join(ai_response_parts)

        # 7. Store in memory
        add_message(session_id, "user", user_message)
        add_message(session_id, "assistant", ai_response)

        return ChatResponse(
            success=True,
            session_id=session_id,
            user_message=user_message,
            generated_query=generated_query if generated_query else None,
            query_type=query_type,
            explanation=explanation,
            result=result_data,
            ai_response=ai_response,
        )

    except KeyError as e:
        return ChatResponse(
            success=False,
            session_id=session_id,
            user_message=user_message,
            ai_response="",
            error=f"Session not found: {str(e)}",
        )
    except Exception as e:
        logger.exception(f"Agent error: {str(e)}")
        return ChatResponse(
            success=False,
            session_id=session_id,
            user_message=user_message,
            ai_response="",
            error=str(e),
        )


def get_history(session_id: str) -> HistoryResponse:
    """Return full conversation history for a session."""
    from datetime import datetime
    history = get_history_window(session_id, max_messages=100)
    messages = [
        HistoryMessage(role=m["role"], content=m["content"], timestamp=datetime.utcnow().isoformat())
        for m in history
    ]
    return HistoryResponse(session_id=session_id, messages=messages)


def clear_session_memory(session_id: str) -> None:
    """Called when a session is destroyed — clears conversation history."""
    clear_history(session_id)
