import math
import uuid
from pathlib import Path

import structlog
import voyageai
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.models.agent_knowledge import AgentKnowledge
from src.schemas.review import ReviewFinding
from src.utils.diff_parser import DiffFile

logger = structlog.get_logger()

_SKIP_SEVERITIES = {"low", "suggestion"}
_MAX_ADDED_LINES = 200


class KnowledgeResult:
    def __init__(self, id: str, domain: str, severity: str, pattern_text: str) -> None:
        self.id = id
        self.domain = domain
        self.severity = severity
        self.pattern_text = pattern_text


class RAGService:
    def __init__(self) -> None:
        self._client = voyageai.AsyncClient(api_key=settings.VOYAGE_API_KEY)  # type: ignore[attr-defined]

    async def _embed(self, texts: list[str]) -> list[list[float]]:
        result = await self._client.embed(texts, model=settings.VOYAGE_MODEL, input_type="document")
        return [list(map(float, e)) for e in result.embeddings]

    def _validate_embedding(self, embedding: list[float]) -> bool:
        if len(embedding) != settings.VOYAGE_EMBEDDING_DIM:
            return False
        return all(math.isfinite(v) for v in embedding)

    def _build_query_text(self, diff_files: list[DiffFile], domain: str | None = None) -> str:
        parts: list[str] = []
        if domain:
            parts.append(f"domain:{domain}")
        line_count = 0
        for df in diff_files:
            for hunk in df.hunks:
                for line in hunk.lines:
                    if line.content.startswith("+") and not line.content.startswith("+++"):
                        parts.append(line.content[1:].strip())
                        line_count += 1
                        if line_count >= _MAX_ADDED_LINES:
                            break
                if line_count >= _MAX_ADDED_LINES:
                    break
        return "\n".join(parts)[:4000]

    async def retrieve_patterns(
        self,
        db: AsyncSession,
        diff_files: list[DiffFile],
        domain: str | None = None,
        top_k: int | None = None,
    ) -> list[KnowledgeResult]:
        k = top_k or settings.AGENT_RAG_TOP_K
        try:
            query_text = self._build_query_text(diff_files, domain)
            if not query_text.strip():
                return []
            embeddings = await self._embed([query_text])
            query_vec = embeddings[0]

            if not self._validate_embedding(query_vec):
                logger.warning("rag_invalid_query_embedding")
                return []

            vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"
            stmt = text(
                """
                SELECT id, domain, severity, pattern_text,
                       1 - (embedding <=> :vec::vector) AS similarity
                FROM agent_knowledge
                WHERE (:domain IS NULL OR domain = :domain)
                AND suppressed = FALSE
                ORDER BY embedding <=> :vec::vector
                LIMIT :k
                """
            )
            result = await db.execute(stmt, {"vec": vec_str, "domain": domain, "k": k})
            rows = result.fetchall()
            if rows:
                await db.execute(
                    text("UPDATE agent_knowledge SET usage_count = usage_count + 1 WHERE id = ANY(:ids)"),
                    {"ids": [str(r[0]) for r in rows]},
                )
            return [KnowledgeResult(id=str(r[0]), domain=r[1], severity=r[2], pattern_text=r[3]) for r in rows]
        except Exception as e:
            logger.warning("rag_retrieve_failed", error=str(e))
            return []

    async def store_findings(
        self,
        db: AsyncSession,
        review_id: uuid.UUID,
        repository_id: uuid.UUID,
        findings: list[ReviewFinding],
        diff_files: list[DiffFile],
    ) -> None:
        storable = [f for f in findings if f.severity not in _SKIP_SEVERITIES]
        if not storable:
            return

        texts = [f.body for f in storable]
        try:
            embeddings = await self._embed(texts)
        except Exception as e:
            logger.warning("rag_embed_failed_on_store", error=str(e))
            return

        entries: list[AgentKnowledge] = []
        for finding, embedding in zip(storable, embeddings, strict=True):
            if not self._validate_embedding(embedding):
                logger.warning("rag_invalid_embedding", file_path=finding.file_path)
                continue

            ext = Path(finding.file_path).suffix or None
            vec_str = "[" + ",".join(str(v) for v in embedding) + "]"

            try:
                dedup_result = await db.execute(
                    text(
                        """
                        SELECT COUNT(*) FROM agent_knowledge
                        WHERE domain = :domain
                        AND 1 - (embedding <=> :vec::vector) > :threshold
                        """
                    ),
                    {
                        "domain": finding.category,
                        "vec": vec_str,
                        "threshold": 1.0 - settings.AGENT_RAG_DEDUP_THRESHOLD,
                    },
                )
                count = dedup_result.scalar() or 0
                if count > 0:
                    continue
            except Exception as e:
                logger.warning("rag_dedup_check_failed", error=str(e), file_path=finding.file_path)
                continue

            entries.append(
                AgentKnowledge(
                    repository_id=repository_id,
                    review_id=review_id,
                    domain=finding.category,
                    severity=finding.severity,
                    pattern_text=finding.body,
                    file_extension=ext,
                    embedding=embedding,
                )
            )

        if not entries:
            return

        for entry in entries:
            db.add(entry)

        try:
            await db.flush()
        except Exception as e:
            await db.rollback()
            logger.warning("rag_flush_failed", error=str(e), count=len(entries))
