import uuid
from datetime import datetime

from pydantic import BaseModel

from src.models.repository import Repository


class RepositoryCreate(BaseModel):
    github_owner: str
    github_repo: str


class RepositoryUpdate(BaseModel):
    is_active: bool


class RepositoryResponse(BaseModel):
    id: uuid.UUID
    github_owner: str
    github_repo: str
    is_active: bool
    webhook_registered: bool
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm(cls, repo: Repository) -> "RepositoryResponse":
        return cls(
            id=repo.id,
            github_owner=repo.github_owner,
            github_repo=repo.github_repo,
            is_active=repo.is_active,
            webhook_registered=repo.github_webhook_id is not None,
            created_at=repo.created_at,
        )
