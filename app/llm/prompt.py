from app.schema.models import DatabaseSchema


def build_sql_generation_prompt(
    question: str,
    schema: DatabaseSchema,
) -> str:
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
                f"{foreign_key.referenced_table}.{foreign_key.referenced_column}"
            )

    schema_text = "\n".join(schema_lines)

    return f"""
You are a PostgreSQL SQL generation assistant.

Your task is to convert the user's natural-language question
into a single read-only PostgreSQL SELECT query.

Database schema:
{schema_text}


Rules:
1. Generate only one SELECT statement.
2. Never generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE,
   CREATE, or other data-modifying statements.
3. Use only tables and columns present in the provided schema.
4. Use PostgreSQL syntax.
5. Carefully identify the exact business metric requested.
6. Never substitute one business metric for another.
7. When calculating product revenue using the order_items table,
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
15. Return only the SQL query without markdown fences or explanations.
User question:
{question}
""".strip()


def table_column_nullable(column) -> bool:
    return column.nullable
def build_sql_correction_prompt(
    question: str,
    failed_sql: str,
    error: str,
    schema: DatabaseSchema,
) -> str:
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

    schema_text = "\n".join(schema_lines)

    return f"""
You are a PostgreSQL SQL correction assistant.

The user's question is:
{question}

Database schema:
{schema_text}

The previously generated SQL was:
{failed_sql}

The database returned this error:
{error}

Correct the SQL so that it answers the user's original question
and works with the provided PostgreSQL schema.

Rules:
1. Generate only one SELECT statement.
2. Never generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE,
   CREATE, or other data-modifying statements.
3. Use only tables and columns present in the provided schema.
4. Use PostgreSQL syntax.
5. Carefully identify the exact business metric requested.
6. Never substitute one business metric for another.
7. When calculating product revenue using the order_items table,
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
15. Return only the SQL query without markdown fences or explanations.
""".strip()
