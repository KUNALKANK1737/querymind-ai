from unittest.mock import Mock, patch

import pytest

from app.services.query_service import (
    MAX_CORRECTION_ATTEMPTS,
    run_query,
)
from app.sql.validator import SQLValidationError

def test_run_query_end_to_end():
    with patch(
        "app.services.query_service.generate_sql",
        return_value=(
            "SELECT state FROM customers "
            "WHERE state IS NOT NULL LIMIT 1"
        ),
    ):
        response = run_query(
            "Which state has the highest number of customers?"
        )

    assert response["question"] == (
        "Which state has the highest number of customers?"
    )
    assert response["sql"]
    assert "SELECT" in response["sql"].upper()
    assert response["columns"]
    assert response["results"]
    assert response["pagination"]["page"] == 1
    assert response["pagination"]["page_size"] == 10
    assert "state" in response["results"][0]


def test_run_query_passes_pagination_parameters():
    mock_result = {
        "columns": [{"name": "id", "data_type": "integer"}],
        "rows": [{"id": 11}],
        "pagination": {
            "page": 2,
            "page_size": 5,
            "total_rows": 25,
            "total_pages": 5,
        },
    }

    with (
        patch(
            "app.services.query_service.get_database_engine",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.introspect_database",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.generate_sql",
            return_value="SELECT id FROM customers",
        ),
        patch(
            "app.services.query_service.execute_safe_sql",
            return_value=mock_result,
        ) as mock_execute,
    ):
        result = run_query(
            "Show customers",
            page=2,
            page_size=5,
        )

    mock_execute.assert_called_once_with(
        engine=mock_execute.call_args.kwargs["engine"],
        sql="SELECT id FROM customers",
        page=2,
        page_size=5,
    )

    assert result["pagination"] == mock_result["pagination"]
    assert result["results"] == mock_result["rows"]

def test_run_query_self_corrects_failed_sql():
    corrected_sql = (
        "SELECT state, COUNT(*) FROM customers GROUP BY state"
    )

    mock_result = {
        "columns": [
            {"name": "state", "data_type": "varchar"},
            {"name": "count", "data_type": "bigint"},
        ],
        "rows": [
            {"state": "Maharashtra", "count": 42},
        ],
        "pagination": {
            "page": 1,
            "page_size": 10,
            "total_rows": 1,
            "total_pages": 1,
        },
    }

    with (
        patch(
            "app.services.query_service.get_database_engine",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.introspect_database",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.generate_sql",
            return_value="SELECT invalid_column FROM customers",
        ),
        patch(
            "app.services.query_service.correct_sql",
            return_value=corrected_sql,
        ),
        patch(
            "app.services.query_service.execute_safe_sql",
            side_effect=[
                SQLValidationError(
                    "Column invalid_column does not exist."
                ),
                mock_result,
            ],
        ),
    ):
        result = run_query(
            "Which state has the highest number of customers?"
        )

    assert result["sql"] == corrected_sql
    assert result["columns"] == mock_result["columns"]
    assert result["results"] == mock_result["rows"]
    assert result["pagination"] == mock_result["pagination"]

def test_run_query_stops_after_max_correction_attempts():
    with (
        patch(
            "app.services.query_service.get_database_engine",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.introspect_database",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.generate_sql",
            return_value="SELECT invalid_column FROM customers",
        ),
        patch(
            "app.services.query_service.correct_sql",
            return_value="SELECT another_invalid_column FROM customers",
        ) as mock_correct,
        patch(
            "app.services.query_service.execute_safe_sql",
            side_effect=SQLValidationError("Invalid SQL query."),
        ) as mock_execute,
    ):
        with pytest.raises(SQLValidationError):
            run_query(
                "Which state has the highest number of customers?"
            )

    assert mock_execute.call_count == MAX_CORRECTION_ATTEMPTS + 1
    assert mock_correct.call_count == MAX_CORRECTION_ATTEMPTS

def test_run_query_does_not_retry_unexpected_errors():
    with (
        patch(
            "app.services.query_service.get_database_engine",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.introspect_database",
            return_value=Mock(),
        ),
        patch(
            "app.services.query_service.generate_sql",
            return_value="SELECT 1",
        ),
        patch(
            "app.services.query_service.execute_safe_sql",
            side_effect=TypeError("Unexpected programming error"),
        ),
        patch(
            "app.services.query_service.correct_sql",
        ) as mock_correct,
    ):
        with pytest.raises(
            TypeError,
            match="Unexpected programming error",
        ):
            run_query("Return a simple result")

    mock_correct.assert_not_called()