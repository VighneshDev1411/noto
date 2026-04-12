import uuid
from datetime import datetime

from pydantic import BaseModel


class ReviewFinding(BaseModel):
    file_path: str
    line_number: int
    side: str = "RIGHT"
    severity: str
    category: str
    body: str
    confidence_score: int | None = None


class ReviewResult(BaseModel):
    findings: list[ReviewFinding]
    summary: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    original_finding_count: int = 0
    filtered_finding_count: int = 0


class ReviewCommentResponse(BaseModel):
    id: uuid.UUID
    file_path: str
    line_number: int
    severity: str
    category: str
    body: str
    confidence_score: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewResponse(BaseModel):
    id: uuid.UUID
    pr_number: int
    summary: str | None
    status: str
    cost_usd: float | None
    input_tokens: int | None
    output_tokens: int | None
    duration_ms: int | None
    original_finding_count: int | None = None
    filtered_finding_count: int | None = None
    comments: list[ReviewCommentResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}
