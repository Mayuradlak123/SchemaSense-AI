"""
LLM Service using Groq — adapted for SchemaSense AI.
Provides query generation for multiple database types.
"""
import os
from groq import Groq
from core.logger import logger


class LLMService:
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY", "")
        if not self.api_key:
            logger.warning("⚠️  GROQ_API_KEY not found in environment variables.")
        self.client = Groq(api_key=self.api_key)
        self.model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        logger.info(f"✅ LLMService initialized with model: {self.model}")

    def generate_response(
        self,
        system_prompt: str,
        user_query: str,
        conversation_history: list | None = None,
    ) -> str:
        """Core method — builds message list and calls Groq."""
        messages = [{"role": "system", "content": system_prompt}]

        if conversation_history:
            for msg in conversation_history:
                messages.append(msg)

        messages.append({"role": "user", "content": user_query})

        try:
            logger.info(f"🤖 Generating LLM response. Model: {self.model}, Messages: {len(messages)}")
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,
                max_tokens=2048,
                top_p=1,
                stream=False,
                stop=None,
            )
            response = completion.choices[0].message.content
            logger.info("✅ LLM Response generated successfully")
            return response
        except Exception as e:
            logger.exception(f"❌ Error communicating with Groq API: {str(e)}")
            return f"Error generating response: {str(e)}"

    def generate_sql_query(
        self,
        db_type: str,
        schema_info: str,
        user_query: str,
        history: list | None = None,
    ) -> str:
        """Generate SQL query for relational databases (MySQL, PostgreSQL, SQLite, SQL Server)."""
        system_prompt = f"""You are an expert {db_type} database developer and SQL query writer.

Your job is to generate a SINGLE valid {db_type} SQL query based on the user's natural language request and the provided schema.

DATABASE SCHEMA:
{schema_info}

STRICT RULES:
1. Return ONLY the SQL query. No markdown code blocks, no explanations, no comments.
2. The query must be complete and executable.
3. Always use proper {db_type} syntax.
4. If the request is ambiguous, make a reasonable assumption and write the query.
5. Use table and column names EXACTLY as they appear in the schema.
6. For SELECT queries, limit results to 100 rows unless the user specifies otherwise.
7. NEVER generate DROP, DELETE, TRUNCATE, or any destructive queries.

After the query on a new line starting with "EXPLANATION:", provide a one-line plain English explanation of what the query does."""
        return self.generate_response(system_prompt, user_query, history)

    def generate_mongo_query(
        self,
        schema_info: str,
        user_query: str,
        history: list | None = None,
    ) -> str:
        """Generate MongoDB query or aggregation pipeline."""
        system_prompt = f"""You are an expert MongoDB developer.

Your job is to generate a valid MongoDB query based on the user's natural language request and the provided schema.

DATABASE SCHEMA (Collections & Fields):
{schema_info}

STRICT RULES:
1. Return ONLY the MongoDB query as valid JSON/Python dict. No markdown, no explanations.
2. Format: {{"collection": "name", "operation": "find|aggregate|countDocuments", "query": {{...}}, "options": {{...}}}}
3. For aggregation, use: {{"collection": "name", "operation": "aggregate", "pipeline": [...]}}
4. Use field names EXACTLY as they appear in the schema.
5. NEVER generate destructive operations (delete, drop, remove).
6. Always include a limit of 100 unless user specifies otherwise.

After the JSON on a new line starting with "EXPLANATION:", provide a one-line plain English explanation."""
        return self.generate_response(system_prompt, user_query, history)

    def generate_general_response(
        self,
        db_type: str,
        schema_info: str,
        user_query: str,
        history: list | None = None,
    ) -> str:
        """Handle general questions about the database (not query generation)."""
        system_prompt = f"""You are an expert database analyst helping a user understand their {db_type} database.

DATABASE SCHEMA:
{schema_info}

Answer the user's question about the database in a clear, concise way.
If they ask for a query, generate it. If they ask for analysis, provide it.
Always be helpful and specific to their schema."""
        return self.generate_response(system_prompt, user_query, history)


# Singleton instance
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
