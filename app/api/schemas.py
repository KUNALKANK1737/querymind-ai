from pydantic import BaseModel, Field

class QueryRequest(BaseModel):
    question: str
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)

class ColumnMetadata(BaseModel):
    name: str
    data_type: str

class PaginationMetadata(BaseModel):
    page: int
    page_size: int
    total_rows: int
    total_pages: int

class QueryResponse(BaseModel):
    question: str
    sql: str
    columns: list[ColumnMetadata]
    results: list[dict]
    pagination: PaginationMetadata

class ErrorResponse(BaseModel):
    error: str
    detail: str