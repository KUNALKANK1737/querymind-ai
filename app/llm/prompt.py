
from app.schema.models import DatabaseSchema


def table_column_nullable(column) -> bool:
    return column.nullable


def build_schema_text(schema: DatabaseSchema) -> str:
    schema_lines = []

    for table in schema.tables:
        schema_lines.append(f"Table: {table.name}")

        for column in table.columns:
            nullable = "NULL" if table_column_nullable(column) else "NOT NULL"
            schema_lines.append(
                f"  - {column.name}: {column.data_type} ({nullable})"
            )

        if table.primary_keys:
            schema_lines.append(
                f"  Primary key: {', '.join(table.primary_keys)}"
            )

        for foreign_key in table.foreign_keys:
            schema_lines.append(
                "  Foreign key: "
                f"{foreign_key.column} -> "
                f"{foreign_key.referenced_table}."
                f"{foreign_key.referenced_column}"
            )

    return "\n".join(schema_lines)


SQL_GENERATION_RULES = """
1. Generate only one read-only SELECT statement.
2. Never generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE,
   CREATE, or other data-modifying statements.
3. Use only tables and columns present in the provided schema.
4. Use PostgreSQL syntax.
5. Carefully identify the exact business metric requested.
6. Never substitute one business metric for another.
7. When calculating product revenue using order_items,
   calculate it as SUM(quantity * unit_price).
8. When calculating quantity sold, use SUM(quantity).
9. If both revenue and quantity are requested, calculate and return
   both as separate columns.
10. When the user asks for top products by revenue, rank by total
    revenue, not quantity sold.
11. Use the correct GROUP BY columns for non-aggregated selections.
12. If a table is assigned an alias, always use that alias consistently.
13. Never reference the original table name after assigning an alias.
14. Verify that every table reference matches its FROM or JOIN alias.
15. Every column must belong to the table or alias it references.
16. Verify that each referenced column exists in that specific table.
17. Never assume a column exists because it exists in another table.
18. To retrieve customer names, JOIN customers using
    customers.customer_id = orders.customer_id.
19. The orders table does not contain a customer name column.
20. When calculating customer spending from orders, use
    SUM(orders.total_amount), unless the user explicitly asks
    about payments.
21. Never invent table names, column names, or relationships.
22. Return only the SQL query without markdown fences or explanations.
""".strip()


def build_sql_generation_prompt(
    question: str,
    schema: DatabaseSchema,
) -> str:
    schema_text = build_schema_text(schema)

    return f"""
You are an expert PostgreSQL SQL generation assistant.

Your task is to convert the user's natural-language question
into a single read-only PostgreSQL SELECT query.

DATABASE SCHEMA:
{schema_text}

RULES:
{SQL_GENERATION_RULES}

Before returning the SQL:
- Check every table and column against the schema.
- Check every table alias and JOIN condition.
- Check that aggregate calculations match the requested metric.
- Check that all non-aggregated selected columns are grouped correctly.

USER QUESTION:
{question}
""".strip()


def build_sql_correction_prompt(
    question: str,
    failed_sql: str,
    error: str,
    schema: DatabaseSchema,
) -> str:
    schema_text = build_schema_text(schema)

    return f"""
You are an expert PostgreSQL SQL correction assistant.

Your task is to fix the previously generated SQL while preserving
the user's original business intent.

USER QUESTION:
{question}

DATABASE SCHEMA:
{schema_text}

PREVIOUSLY GENERATED SQL:
{failed_sql}

DATABASE ERROR:
{error}

RULES:
{SQL_GENERATION_RULES}

CORRECTION INSTRUCTIONS:
1. Identify the exact cause of the database error.
2. Check the failed SQL against the actual database schema.
3. Replace invalid table or column references with valid ones.
4. Correct table aliases and JOIN conditions where necessary.
5. Preserve the original requested business metric.
6. Do not introduce unrelated calculations or columns.
7. Return only the corrected SQL query without markdown fences
   or explanations.
""".strip()
