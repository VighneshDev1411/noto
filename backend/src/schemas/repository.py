import uuid
from datetime import datetime

from pydantic import BaseModel


class RepositoryCreate(BaseModel):
    github_owner: str
    github_repo: str
    webhook_secret: str


class RepositoryUpdate(BaseModel):
    is_active: bool


class RepositoryResponse(BaseModel):
    id: uuid.UUID
    github_owner: str
    github_repo: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
