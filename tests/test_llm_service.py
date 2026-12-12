
from unittest.mock import Mock, patch

from app.llm.service import generate_sql


def test_generate_sql_from_question():
    mock_schema = Mock()
    mock_client = Mock()
    mock_client.generate.return_value = (
        "SELECT state FROM customers"
    )

    with patch(
        "app.llm.service.build_sql_generation_prompt",
        return_value="Mock SQL generation prompt",
    ):
        sql = generate_sql(
            question="Which state has the highest number of customers?",
            schema=mock_schema,
            client=mock_client,
        )

    assert sql
    assert "SELECT" in sql.upper()
    assert "CUSTOMERS" in sql.upper()
    assert "STATE" in sql.upper()

    mock_client.generate.assert_called_once_with(
        "Mock SQL generation prompt"
    )
