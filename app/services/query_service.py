from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app.db.session import get_database_engine
from app.llm.ollama import OllamaClient
from app.llm.service import correct_sql, generate_sql
from app.schema.introspector import introspect_database
from app.sql.executor import DatabaseUnavailableError
from app.sql.service import execute_safe_sql
from app.sql.validator import SQLValidationError

MAX_CORRECTION_ATTEMPTS = 2


def run_query(
    question: str,
    page: int = 1,
    page_size: int = 10,
) -> dict:
    engine = get_database_engine()

    try:
        schema = introspect_database(engine)
    except DBAPIError as exc:
        original_error = exc.orig
        sqlstate = getattr(original_error, "sqlstate", None)

        if exc.connection_invalidated or (
            isinstance(sqlstate, str) and sqlstate.startswith("08")
        ):
            raise DatabaseUnavailableError(
                "Database connection is unavailable."
            ) from exc

        raise

    client = OllamaClient()
    client = OllamaClient()

    sql = generate_sql(
        question=question,
        schema=schema,
        client=client,
    )

    for attempt in range(MAX_CORRECTION_ATTEMPTS + 1):
        try:
            result = execute_safe_sql(
                engine=engine,
                sql=sql,
                page=page,
                page_size=page_size,
            )

            return {
                "question": question,
                "sql": sql,
                "columns": result["columns"],
                "results": result["rows"],
                "pagination": result["pagination"],
            }

        except (SQLValidationError, SQLAlchemyError) as exc:
            if attempt >= MAX_CORRECTION_ATTEMPTS:
                raise

            sql = correct_sql(
                question=question,
                failed_sql=sql,
                error=str(exc),
                schema=schema,
                client=client,
            )

    raise RuntimeError("Query execution failed unexpectedly.")