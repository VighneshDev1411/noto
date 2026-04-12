import uuid
from datetime import datetime

from pydantic import BaseModel


class AutoFixResponse(BaseModel):
    id: uuid.UUID
    review_id: uuid.UUID
    status: str
    fix_pr_number: int | None
    fix_pr_url: str | None
    findings_count: int
    applied_count: int
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AutoFixStatusResponse(BaseModel):
    id: uuid.UUID
    status: str
    fix_pr_url: str | None
    applied_count: int
    findings_count: int

    model_config = {"from_attributes": True}
