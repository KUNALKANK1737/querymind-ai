
from psycopg import adapters
from sqlalchemy import text
from sqlalchemy.engine import Engine


def execute_sql(
    engine: Engine,
    sql: str,
    timeout_ms: int | None = None,
) -> dict:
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
