from unittest.mock import Mock, call, patch

import pytest

from app.sql.service import execute_safe_sql
from app.sql.validator import SQLValidationError


def test_execute_safe_select():
    engine = Mock()

    count_result = {
        "columns": [{"name": "total_rows", "data_type": "bigint"}],
        "rows": [{"total_rows": 2}],
    }

    page_result = {
        "columns": [
            {"name": "id", "data_type": "integer"},
            {"name": "state", "data_type": "varchar"},
        ],
        "rows": [
            {"id": 1, "state": "Maharashtra"},
            {"id": 2, "state": "Gujarat"},
        ],
    }

    with (
        patch(
            "app.sql.service.validate_sql",
            return_value="SELECT * FROM customers",
        ) as mock_validate,
        patch(
            "app.sql.service.execute_sql",
            side_effect=[count_result, page_result],
        ) as mock_execute,
    ):
        result = execute_safe_sql(
            engine,
            "SELECT * FROM customers",
        )

    assert result == {
        "columns": page_result["columns"],
        "rows": page_result["rows"],
        "pagination": {
            "page": 1,
            "page_size": 10,
            "total_rows": 2,
            "total_pages": 1,
        },
    }

    mock_validate.assert_called_once_with(
        "SELECT * FROM customers"
    )
    assert mock_execute.call_count == 2


def test_execute_safe_sql_paginates_results():
    engine = Mock()

    count_result = {
        "columns": [{"name": "total_rows", "data_type": "bigint"}],
        "rows": [{"total_rows": 25}],
    }

    page_result = {
        "columns": [{"name": "id", "data_type": "integer"}],
        "rows": [{"id": 11}, {"id": 12}],
    }

    with (
        patch(
            "app.sql.service.validate_sql",
            return_value="SELECT id FROM customers",
        ),
        patch(
            "app.sql.service.execute_sql",
            side_effect=[count_result, page_result],
        ) as mock_execute,
    ):
        result = execute_safe_sql(
            engine,
            "SELECT id FROM customers",
            page=2,
            page_size=10,
        )

    assert result["rows"] == [{"id": 11}, {"id": 12}]
    assert result["pagination"] == {
        "page": 2,
        "page_size": 10,
        "total_rows": 25,
        "total_pages": 3,
    }

    expected_page_sql = (
        "SELECT * FROM (SELECT id FROM customers) "
        "AS querymind_result LIMIT 10 OFFSET 10"
    )

    assert mock_execute.call_args_list[1] == call(
        engine,
        expected_page_sql,
    )


def test_execute_safe_sql_rejects_invalid_sql():
    engine = Mock()

    with (
        patch(
            "app.sql.service.validate_sql",
            side_effect=SQLValidationError("Invalid SQL query."),
        ),
        patch("app.sql.service.execute_sql") as mock_execute,
        pytest.raises(SQLValidationError, match="Invalid SQL query."),
    ):
        execute_safe_sql(
            engine,
            "DROP TABLE customers",
        )

    mock_execute.assert_not_called()


def test_execute_safe_sql_rejects_invalid_page():
    with pytest.raises(ValueError, match="Page must be a positive integer."):
        execute_safe_sql(
            Mock(),
            "SELECT * FROM customers",
            page=0,
        )


def test_execute_safe_sql_rejects_invalid_page_size():
    with pytest.raises(
        ValueError,
        match="Page size must be between 1 and 100.",
    ):
        execute_safe_sql(
            Mock(),
            "SELECT * FROM customers",
            page_size=101,
        )