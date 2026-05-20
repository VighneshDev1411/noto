import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class SpanDTO(BaseModel):
    id: uuid.UUID
    node_name: str
    started_at: datetime
    duration_ms: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    status: Literal["ok", "error"]
    error_message: str | None = None
    input_payload: dict[str, object] | None = None
    output_payload: dict[str, object] | None = None
    attributes: dict[str, object] | None = None

    model_config = {"from_attributes": True}


class TraceResponse(BaseModel):
    review_id: uuid.UUID
    total_duration_ms: int
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    spans: list[SpanDTO]
