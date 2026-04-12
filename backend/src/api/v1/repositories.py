import secrets
import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user
from src.config import settings
from src.database import get_db
from src.models.repository import Repository
from src.models.user import User
from src.schemas.repository import RepositoryCreate, RepositoryResponse, RepositoryUpdate
from src.services.github import GitHubAPIError, GitHubService

logger = structlog.get_logger()

router = APIRouter()


@router.get("/repositories", response_model=list[RepositoryResponse])
async def list_repositories(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RepositoryResponse]:
    result = await db.execute(
        select(Repository).where(Repository.user_id == current_user.id).order_by(Repository.created_at.desc())
    )
    repos = result.scalars().all()
    return [RepositoryResponse.from_orm(r) for r in repos]


@router.post("/repositories", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def create_repository(
    body: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RepositoryResponse:
    existing = await db.execute(
        select(Repository).where(
            Repository.user_id == current_user.id,
            Repository.github_owner == body.github_owner,
            Repository.github_repo == body.github_repo,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Repository already registered")

    webhook_secret = secrets.token_hex(32)

    repo = Repository(
        user_id=current_user.id,
        github_owner=body.github_owner,
        github_repo=body.github_repo,
        webhook_secret=webhook_secret,
        is_active=True,
    )
    db.add(repo)
    await db.flush()

    if settings.WEBHOOK_BASE_URL:
        webhook_url = f"{settings.WEBHOOK_BASE_URL.rstrip('/')}/api/v1/webhooks/github"
        github = GitHubService()
        try:
            hook_id = await github.create_webhook(
                owner=body.github_owner,
                repo=body.github_repo,
                webhook_url=webhook_url,
                secret=webhook_secret,
            )
            repo.github_webhook_id = hook_id
        except GitHubAPIError as e:
            logger.warning("webhook_registration_failed", owner=body.github_owner, repo=body.github_repo, error=str(e))
        finally:
            await github.close()

    await db.commit()
    await db.refresh(repo)
    return RepositoryResponse.from_orm(repo)


@router.patch("/repositories/{repo_id}", response_model=RepositoryResponse)
async def update_repository(
    repo_id: uuid.UUID,
    body: RepositoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RepositoryResponse:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    repo = result.scalar_one_or_none()
    if repo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    if repo.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your repository")

    repo.is_active = body.is_active
    await db.commit()
    await db.refresh(repo)
    return RepositoryResponse.from_orm(repo)


@router.delete("/repositories/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    repo = result.scalar_one_or_none()
    if repo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    if repo.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your repository")

    if repo.github_webhook_id is not None:
        github = GitHubService()
        try:
            await github.delete_webhook(repo.github_owner, repo.github_repo, repo.github_webhook_id)
        except GitHubAPIError as e:
            logger.warning("webhook_deletion_failed", repo=repo.github_repo, error=str(e))
        finally:
            await github.close()

    await db.delete(repo)
    await db.commit()
