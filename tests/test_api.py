from unittest.mock import patch

from fastapi.testclient import TestClient
from app.llm.ollama import OllamaError
from app.main import app
from app.sql.validator import SQLValidationError
from app.sql.executor import (
    DatabaseUnavailableError,
    QueryTimeoutError,
)

client = TestClient(app)


def test_query_endpoint():
    with patch(
        "app.api.routes.run_query",
        return_value={
            "question": "Which state has the highest number of customers?",
            "sql": "SELECT state, COUNT(*) FROM customers GROUP BY state",
            "columns": [
                {"name": "state", "data_type": "varchar"},
                {"name": "count", "data_type": "bigint"},
            ],
            "results": [
                {"state": "Maharashtra", "count": 42},
            ],
            "pagination": {
                "page": 1,
                "page_size": 10,
                "total_rows": 42,
                "total_pages": 5,
            },
        },
    ):
        response = client.post(
            "/api/v1/query",
            json={
                "question": "Which state has the highest number of customers?"
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["question"] == (
        "Which state has the highest number of customers?"
    )
    assert data["sql"]
    assert data["columns"][0]["name"] == "state"
    assert data["results"][0]["state"] == "Maharashtra"
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["total_rows"] == 42


def test_query_endpoint_passes_pagination_parameters():
    with patch(
        "app.api.routes.run_query",
        return_value={
            "question": "Show customers",
            "sql": "SELECT * FROM customers",
            "columns": [{"name": "id", "data_type": "integer"}],
            "results": [{"id": 11}],
            "pagination": {
                "page": 2,
                "page_size": 5,
                "total_rows": 25,
                "total_pages": 5,
            },
        },
    ) as mock_run_query:
        response = client.post(
            "/api/v1/query",
            json={
                "question": "Show customers",
                "page": 2,
                "page_size": 5,
            },
        )

    assert response.status_code == 200

    mock_run_query.assert_called_once_with(
        question="Show customers",
        page=2,
        page_size=5,
    )

    assert response.json()["pagination"]["page"] == 2


def test_query_endpoint_rejects_invalid_page():
    response = client.post(
        "/api/v1/query",
        json={
            "question": "Show customers",
            "page": 0,
        },
    )

    assert response.status_code == 422


def test_query_endpoint_rejects_invalid_page_size():
    response = client.post(
        "/api/v1/query",
        json={
            "question": "Show customers",
            "page_size": 101,
        },
    )

    assert response.status_code == 422


def test_query_endpoint_returns_400_for_invalid_sql():
    with patch(
        "app.api.routes.run_query",
        side_effect=SQLValidationError(
            "Only SELECT queries are allowed."
        ),
    ):
        response = client.post(
            "/api/v1/query",
            json={"question": "Delete all customers"},
        )

    assert response.status_code == 400

    data = response.json()

    assert data["detail"] == "Only SELECT queries are allowed."


def test_query_endpoint_returns_503_when_ollama_unavailable():
    with patch(
        "app.api.routes.run_query",
        side_effect=OllamaError("Connection refused"),
    ):
        response = client.post(
            "/api/v1/query",
            json={"question": "Show customers"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The SQL generation service is currently unavailable."
    )
def test_query_endpoint_returns_503_when_database_unavailable():
    with patch(
        "app.api.routes.run_query",
        side_effect=DatabaseUnavailableError("Connection failed"),
    ):
        response = client.post(
            "/api/v1/query",
            json={"question": "Show customers"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The database is currently unavailable."
    )


def test_query_endpoint_returns_504_when_query_times_out():
    with patch(
        "app.api.routes.run_query",
        side_effect=QueryTimeoutError("Query timed out"),
    ):
        response = client.post(
            "/api/v1/query",
            json={"question": "Show customers"},
        )

    assert response.status_code == 504
    assert response.json()["detail"] == (
        "The database query exceeded its allowed execution time."
    )