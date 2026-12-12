import httpx
import pytest
from unittest.mock import Mock, patch

from app.llm.ollama import OllamaClient, OllamaError




def test_ollama_generate():
    mock_response = Mock()
    mock_response.json.return_value = {
        "response": "SUCCESS"
    }

    with patch(
        "app.llm.ollama.httpx.post",
        return_value=mock_response,
    ) as mock_post:
        response = OllamaClient().generate(
            "Return only the word: SUCCESS"
        )

    assert response == "SUCCESS"

    mock_post.assert_called_once_with(
        "http://localhost:11434/api/generate",
        json={
            "model": "qwen2.5:3b",
            "prompt": "Return only the word: SUCCESS",
            "stream": False,
        },
        timeout=300.0,
    )

    mock_response.raise_for_status.assert_called_once()


def test_ollama_connection_error():
    with patch(
        "app.llm.ollama.httpx.post",
        side_effect=httpx.ConnectError("Connection refused"),
    ):
        with pytest.raises(OllamaError):
            OllamaClient().generate("Test prompt")


def test_ollama_timeout():
    with patch(
        "app.llm.ollama.httpx.post",
        side_effect=httpx.TimeoutException("Request timed out"),
    ):
        with pytest.raises(OllamaError):
            OllamaClient().generate("Test prompt")

