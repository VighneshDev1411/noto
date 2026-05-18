from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.schemas.review import ReviewFinding
    from src.services.rag import KnowledgeResult
    from src.utils.diff_parser import DiffFile


class NoOpRAGService:
    async def retrieve_patterns(
        self,
        db: AsyncSession,
        diff_files: list[DiffFile],
        domain: str | None = None,
        top_k: int | None = None,
    ) -> list[KnowledgeResult]:
        return []

    async def store_findings(
        self,
        db: AsyncSession,
        review_id: uuid.UUID,
        repository_id: uuid.UUID,
        findings: list[ReviewFinding],
        diff_files: list[DiffFile],
    ) -> None:
        return None
