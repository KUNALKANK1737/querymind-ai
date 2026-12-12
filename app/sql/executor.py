
from psycopg import adapters
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

class DatabaseUnavailableError(RuntimeError):
    """Raised when the database cannot be reached."""


class QueryTimeoutError(TimeoutError):
    """Raised when a database statement exceeds its timeout."""

def execute_sql(
    engine: Engine,
    sql: str,
    timeout_ms: int | None = None,
) -> dict:
    try:
        with engine.connect() as connection:
            with connection.begin():
                # Enforce read-only mode before executing any query.
                connection.exec_driver_sql(
                    "SET TRANSACTION READ ONLY"
                )

                # Apply a transaction-local statement timeout.
                if timeout_ms is not None:
                    connection.execute(
                        text(
                            "SELECT set_config("
                            "'statement_timeout', :timeout, true"
                            ")"
                        ),
                        {"timeout": f"{timeout_ms}ms"},
                    )

                result = connection.execute(text(sql))

                # Extract column metadata from PostgreSQL.
                description = result.cursor.description

                columns = []

                for column in description:
                    type_info = adapters.types.get(column.type_code)

                    columns.append(
                        {
                            "name": column.name,
                            "data_type": (
                                type_info.name if type_info else "unknown"
                            ),
                        }
                    )

                # Extract query rows.
                rows = [
                    dict(row._mapping)
                    for row in result
                ]

                return {
                    "columns": columns,
                    "rows": rows,
                }

    except DBAPIError as exc:
        original_error = exc.orig
        sqlstate = getattr(original_error, "sqlstate", None)
        error_message = str(original_error).lower()

        if (
            sqlstate == "57014"
            and "statement timeout" in error_message
        ):
            raise QueryTimeoutError(
                "Database query exceeded its allowed execution time."
            ) from exc

        if exc.connection_invalidated or sqlstate in {
            "08000",
            "08001",
            "08003",
            "08004",
            "08006",
            "08007",
            "08P01",
        }:
            raise DatabaseUnavailableError(
                "Database connection is unavailable."
            ) from exc

        raise
