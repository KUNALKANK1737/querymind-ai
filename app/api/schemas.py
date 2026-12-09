from pydantic import BaseModel


class QueryRequest(BaseModel):
    question: str


class ColumnMetadata(BaseModel):
    name: str
    data_type: str


class QueryResponse(BaseModel):
    question: str
    sql: str
    columns: list[ColumnMetadata]
    results: list[dict]


class ErrorResponse(BaseModel):
    error: str
    detail: str
    