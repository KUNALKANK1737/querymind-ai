from app.schema.models import DatabaseSchema


def build_schema_text(schema: DatabaseSchema) -> str:
    schema_lines = []

    for table in schema.tables:
        columns = ", ".join(
            f"{column.name}:{column.data_type}"
            for column in table.columns
        )

        schema_lines.append(f"{table.name}({columns})")

        for foreign_key in table.foreign_keys:
            schema_lines.append(
                f"FK {table.name}.{foreign_key.column}="
                f"{foreign_key.referenced_table}."
                f"{foreign_key.referenced_column}"
            )

    return "\n".join(schema_lines)


SQL_GENERATION_RULES = """
Generate exactly one read-only PostgreSQL SELECT statement.

Rules:
- Use only supplied tables, columns and foreign keys.
- Never invent schema elements.
- Use valid aliases and JOIN conditions.
- Qualify ambiguous column names.
- Include non-aggregated selected columns in GROUP BY.
- Preserve the user's requested business metrics.
- Customer names come from customers.
- Customer spending = SUM(orders.total_amount).
- Join customers and orders using customer_id.
- Product revenue = SUM(order_items.quantity * order_items.unit_price).
- Quantity sold = SUM(order_items.quantity).
- Return revenue and quantity separately when both are requested.
- Rank products by revenue when revenue is requested.
- Never generate INSERT, UPDATE, DELETE, DROP or multiple statements.
- Return SQL only. No markdown or explanations.
""".strip()


def build_sql_generation_prompt(
    question: str,
    schema: DatabaseSchema,
) -> str:
    return f"""Generate one read-only PostgreSQL SELECT query.

SCHEMA:
{build_schema_text(schema)}

RULES:
{SQL_GENERATION_RULES}

QUESTION:
{question}

Return only SQL."""


def build_sql_correction_prompt(
    question: str,
    failed_sql: str,
    error: str,
    schema: DatabaseSchema,
) -> str:
    return f"""Fix the PostgreSQL query error while preserving the original business intent.

SCHEMA:
{build_schema_text(schema)}

RULES:
{SQL_GENERATION_RULES}

QUESTION:
{question}

FAILED SQL:
{failed_sql}

ERROR:
{error}

Return only the corrected SQL. No explanations."""