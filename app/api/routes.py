
from fastapi import APIRouter, HTTPException

from app.api.schemas import ErrorResponse, QueryRequest, QueryResponse
from app.llm.ollama import OllamaError
from app.services.query_service import run_query
from app.sql.executor import (
    DatabaseUnavailableError,
    QueryTimeoutError,
)
from app.sql.validator import SQLValidationError

router = APIRouter(prefix="/api/v1", tags=["query"])


@router.post(
    "/query",
    response_model=QueryResponse,
    responses={
        400: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
)
def query(request: QueryRequest) -> QueryResponse:
    try:
        result = run_query(
            question=request.question,
            page=request.page,
            page_size=request.page_size,
        )
    except SQLValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc
    except QueryTimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="The database query exceeded its allowed execution time.",
        ) from exc
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="The database is currently unavailable.",
        ) from exc
    except OllamaError as exc:
        raise HTTPException(
            status_code=503,
            detail="The SQL generation service is currently unavailable.",
        ) from exc

    return QueryResponse(**result)
