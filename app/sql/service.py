
from sqlalchemy.engine import Engine

from app.sql.executor import execute_sql
from app.sql.validator import validate_sql

DEFAULT_MAX_ROWS = 1000


def execute_safe_sql(
    engine: Engine,
    sql: str,
    max_rows: int = DEFAULT_MAX_ROWS,
) -> dict:
    validated_sql = validate_sql(sql)

    result = execute_sql(engine, validated_sql)

    return {
        "columns": result["columns"],
        "rows": result["rows"][:max_rows],
    }
