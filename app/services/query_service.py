import logging
import time

from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app.db.session import get_database_engine
from app.llm.ollama import OllamaClient
from app.llm.service import correct_sql, generate_sql
from app.schema.introspector import introspect_database
from app.sql.executor import DatabaseUnavailableError
from app.sql.service import execute_safe_sql
from app.sql.validator import SQLValidationError

MAX_CORRECTION_ATTEMPTS = 2

logger = logging.getLogger(__name__)


def run_query(
    question: str,
    page: int = 1,
    page_size: int = 10,
) -> dict:
    total_start = time.perf_counter()

    # 1. Database connection
    stage_start = time.perf_counter()
    engine = get_database_engine()

    logger.info(
        "Database engine initialization: %.3f seconds",
        time.perf_counter() - stage_start,
    )

    # 2. Schema introspection
    stage_start = time.perf_counter()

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

    logger.info(
        "Schema introspection: %.3f seconds",
        time.perf_counter() - stage_start,
    )

    # 3. Initialize Ollama client once
    client = OllamaClient()

    # 4. Generate SQL
    stage_start = time.perf_counter()

    sql = generate_sql(
        question=question,
        schema=schema,
        client=client,
    )

    logger.info(
        "SQL generation: %.3f seconds",
        time.perf_counter() - stage_start,
    )

    # 5. Execute SQL and correct if necessary
    for attempt in range(MAX_CORRECTION_ATTEMPTS + 1):
        stage_start = time.perf_counter()

        try:
            result = execute_safe_sql(
                engine=engine,
                sql=sql,
                page=page,
                page_size=page_size,
            )

            logger.info(
                "SQL execution and validation: %.3f seconds",
                time.perf_counter() - stage_start,
            )

            logger.info(
                "Total query processing time: %.3f seconds",
                time.perf_counter() - total_start,
            )

            return {
                "question": question,
                "sql": sql,
                "columns": result["columns"],
                "results": result["rows"],
                "pagination": result["pagination"],
            }

        except (SQLValidationError, SQLAlchemyError) as exc:
            logger.warning(
                "Query attempt %s failed: %s",
                attempt + 1,
                str(exc),
            )

            if attempt >= MAX_CORRECTION_ATTEMPTS:
                raise

            correction_start = time.perf_counter()

            sql = correct_sql(
                question=question,
                failed_sql=sql,
                error=str(exc),
                schema=schema,
                client=client,
            )

            logger.info(
                "SQL correction attempt %s: %.3f seconds",
                attempt + 1,
                time.perf_counter() - correction_start,
            )

    raise RuntimeError("Query execution failed unexpectedly.")