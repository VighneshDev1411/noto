import uuid
from datetime import datetime

from pydantic import BaseModel


class ReviewJobResponse(BaseModel):
    id: uuid.UUID
    repository_id: uuid.UUID
    pr_number: int
    pr_action: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
