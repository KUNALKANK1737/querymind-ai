from sqlalchemy.engine import Engine

from app.sql.executor import execute_sql
from app.sql.validator import validate_sql

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100


def execute_safe_sql(
    engine: Engine,
    sql: str,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> dict:
    if isinstance(page, bool) or not isinstance(page, int) or page < 1:
        raise ValueError("Page must be a positive integer.")

    if (
        isinstance(page_size, bool)
        or not isinstance(page_size, int)
        or not 1 <= page_size <= MAX_PAGE_SIZE
    ):
        raise ValueError(
            f"Page size must be between 1 and {MAX_PAGE_SIZE}."
        )

    validated_sql = validate_sql(sql)

    # Remove a trailing semicolon before wrapping the query.
    base_sql = validated_sql.rstrip().removesuffix(";")

    # Calculate the total number of rows.
    count_sql = (
        "SELECT COUNT(*) AS total_rows "
        f"FROM ({base_sql}) AS querymind_count"
    )

    count_result = execute_sql(engine, count_sql)
    total_rows = count_result["rows"][0]["total_rows"]

    # Calculate pagination values.
    offset = (page - 1) * page_size
    total_pages = (
        (total_rows + page_size - 1) // page_size
    )

    # Fetch only the requested page.
    paginated_sql = (
        "SELECT * "
        f"FROM ({base_sql}) AS querymind_result "
        f"LIMIT {page_size} OFFSET {offset}"
    )

    result = execute_sql(engine, paginated_sql)

    return {
        "columns": result["columns"],
        "rows": result["rows"],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_rows": total_rows,
            "total_pages": total_pages,
        },
    }