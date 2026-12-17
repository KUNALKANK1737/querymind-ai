import re

from app.llm.ollama import OllamaClient
from app.llm.prompt import (
    build_sql_correction_prompt,
    build_sql_generation_prompt,
)
from app.schema.models import DatabaseSchema


def clean_sql_response(response: str) -> str:
    """
    Remove Markdown SQL code fences from Ollama responses.
    Preserve raw SQL responses unchanged.
    """

    response = response.strip()

    fenced_match = re.fullmatch(
        r"```(?:sql)?\s*(.*?)\s*```",
        response,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if fenced_match:
        response = fenced_match.group(1).strip()

    if not response:
        raise ValueError("Ollama returned an empty SQL query.")

    return response


def generate_sql(
    question: str,
    schema: DatabaseSchema,
    client: OllamaClient,
) -> str:
    prompt = build_sql_generation_prompt(
        question=question,
        schema=schema,
    )

    response = client.generate(prompt)

    return clean_sql_response(response)


def correct_sql(
    question: str,
    failed_sql: str,
    error: str,
    schema: DatabaseSchema,
    client: OllamaClient,
) -> str:
    prompt = build_sql_correction_prompt(
        question=question,
        failed_sql=failed_sql,
        error=error,
        schema=schema,
    )

    response = client.generate(prompt)

    return clean_sql_response(response)