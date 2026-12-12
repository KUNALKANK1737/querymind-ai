
import pytest
from sqlalchemy.exc import DBAPIError

from app.db.session import get_database_engine
from app.sql.executor import QueryTimeoutError, execute_sql
from unittest.mock import Mock

from sqlalchemy.exc import DBAPIError, OperationalError

from app.sql.executor import (
    DatabaseUnavailableError,
    QueryTimeoutError,
    execute_sql,
)


def test_execute_sql():
    engine = get_database_engine()

    result = execute_sql(
        engine,
        """
        SELECT COUNT(*) AS customer_count
        FROM customers
        """,
    )

    assert result["rows"] == [{"customer_count": 100}]

    assert result["columns"][0]["name"] == "customer_count"
    assert result["columns"][0]["data_type"] != "unknown"


def test_execute_analytics_query():
    engine = get_database_engine()

    result = execute_sql(
        engine,
        """
        SELECT state, COUNT(*) AS customer_count
        FROM customers
        GROUP BY state
        ORDER BY customer_count DESC
        """,
    )

    assert len(result["rows"]) > 0

    column_names = [
        column["name"] for column in result["columns"]
    ]

    assert "state" in column_names
    assert "customer_count" in column_names

    assert "state" in result["rows"][0]
    assert "customer_count" in result["rows"][0]


def test_query_timeout():
    engine = get_database_engine()

    with pytest.raises(QueryTimeoutError):
        execute_sql(
            engine,
            "SELECT pg_sleep(2)",
            timeout_ms=100,
        )

def test_reject_data_modification_at_database_level():
    engine = get_database_engine()

    with pytest.raises(DBAPIError):
        execute_sql(
            engine,
            "DELETE FROM customers WHERE 1=0",
        )


def test_database_connection_error():
    engine = Mock()

    engine.connect.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception("connection failed"),
        connection_invalidated=True,
    )

    with pytest.raises(DatabaseUnavailableError):
        execute_sql(engine, "SELECT 1")