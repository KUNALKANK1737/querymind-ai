import sqlglot
from sqlglot import exp


class SQLValidationError(ValueError):
    """Raised when SQL fails QueryMind safety validation."""


UNSAFE_FUNCTIONS = {
    "nextval",
    "setval",
    "pg_sleep",
}

UNSAFE_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.Into,
)


def validate_sql(sql: str) -> str:
    if not sql.strip():
        raise SQLValidationError("SQL query cannot be empty.")

    try:
        statements = sqlglot.parse(sql, read="postgres")

    except sqlglot.errors.ParseError as exc:
        raise SQLValidationError(
            f"Invalid SQL syntax: {str(exc)[:500]}"
        ) from exc

    if len(statements) != 1:
        raise SQLValidationError(
            "Only one SQL statement is allowed."
        )

    statement = statements[0]

    if not isinstance(statement, exp.Select):
        raise SQLValidationError(
            "Only SELECT queries are allowed."
        )

    for node in statement.walk():

        if isinstance(node, UNSAFE_EXPRESSIONS):
            raise SQLValidationError(
                f"Unsafe SQL operation detected: "
                f"{type(node).__name__}."
            )

        if isinstance(node, exp.Anonymous):
            function_name = node.name.lower()

            if function_name in UNSAFE_FUNCTIONS:
                raise SQLValidationError(
                    f"Unsafe SQL function detected: {function_name}."
                )

    return sql.strip()