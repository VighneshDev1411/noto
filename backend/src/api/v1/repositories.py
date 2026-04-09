import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user
from src.database import get_db
from src.models.repository import Repository
from src.models.user import User
from src.schemas.repository import RepositoryCreate, RepositoryResponse, RepositoryUpdate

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
    return [RepositoryResponse.model_validate(r) for r in repos]


@router.post("/repositories", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def create_repository(
    body: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RepositoryResponse:
    existing = await db.execute(
        select(Repository).where(
            Repository.github_owner == body.github_owner,
            Repository.github_repo == body.github_repo,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Repository already registered")

    repo = Repository(
        user_id=current_user.id,
        github_owner=body.github_owner,
        github_repo=body.github_repo,
        webhook_secret=body.webhook_secret or secrets.token_hex(32),
        is_active=True,
    )
    db.add(repo)
    await db.commit()
    await db.refresh(repo)
    return RepositoryResponse.model_validate(repo)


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
    return RepositoryResponse.model_validate(repo)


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

    await db.delete(repo)
    await db.commit()
