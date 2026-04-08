import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from src.schemas.review import ReviewFinding
from src.services.rag import RAGService
from src.utils.diff_parser import DiffFile, FileStatus


def _make_finding(severity: str, category: str = "security", file_path: str = "src/auth.py") -> ReviewFinding:
    return ReviewFinding(
        file_path=file_path,
        line_number=10,
        severity=severity,
        category=category,
        body=f"A {severity} {category} issue",
    )


def _make_diff_file(path: str = "src/auth.py") -> DiffFile:
    return DiffFile(path=path, status=FileStatus.MODIFIED)


class TestRAGServiceStore:
    async def test_skips_low_severity_findings(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_voyage.embed = AsyncMock(return_value=MagicMock(embeddings=[[0.1] * 1024]))
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = MagicMock()
            mock_db.execute = AsyncMock(return_value=MagicMock(scalar=MagicMock(return_value=0)))
            mock_db.flush = AsyncMock()
            mock_db.add = MagicMock()

            findings = [
                _make_finding("low"),
                _make_finding("suggestion"),
                _make_finding("medium"),
            ]
            await svc.store_findings(
                db=mock_db,
                review_id=uuid.uuid4(),
                repository_id=uuid.uuid4(),
                findings=findings,
                diff_files=[],
            )
            assert mock_voyage.embed.call_count == 1
            embed_texts = mock_voyage.embed.call_args[0][0]
            assert len(embed_texts) == 1
            assert "medium" in embed_texts[0]

    async def test_skips_duplicate_patterns(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_voyage.embed = AsyncMock(return_value=MagicMock(embeddings=[[0.1] * 1024]))
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = MagicMock()
            mock_db.execute = AsyncMock(return_value=MagicMock(scalar=MagicMock(return_value=1)))
            mock_db.flush = AsyncMock()
            mock_db.add = MagicMock()

            findings = [_make_finding("high")]
            await svc.store_findings(
                db=mock_db,
                review_id=uuid.uuid4(),
                repository_id=uuid.uuid4(),
                findings=findings,
                diff_files=[],
            )
            mock_db.add.assert_not_called()

    async def test_does_nothing_with_empty_storable_findings(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = AsyncMock()

            await svc.store_findings(
                db=mock_db,
                review_id=uuid.uuid4(),
                repository_id=uuid.uuid4(),
                findings=[_make_finding("low"), _make_finding("suggestion")],
                diff_files=[],
            )
            mock_voyage.embed.assert_not_called()

    async def test_handles_voyage_embed_failure_gracefully(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_voyage.embed = AsyncMock(side_effect=Exception("voyage down"))
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = AsyncMock()

            await svc.store_findings(
                db=mock_db,
                review_id=uuid.uuid4(),
                repository_id=uuid.uuid4(),
                findings=[_make_finding("critical")],
                diff_files=[],
            )
            mock_db.add.assert_not_called()


class TestRAGServiceRetrieve:
    async def test_returns_empty_list_on_db_error(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_voyage.embed = AsyncMock(return_value=MagicMock(embeddings=[[0.1] * 1024]))
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = AsyncMock()
            mock_db.execute = AsyncMock(side_effect=Exception("db error"))

            result = await svc.retrieve_patterns(db=mock_db, diff_files=[_make_diff_file()])
            assert result == []

    async def test_returns_empty_when_no_added_lines(self) -> None:
        with patch("voyageai.AsyncClient") as mock_cls:
            mock_voyage = MagicMock()
            mock_cls.return_value = mock_voyage

            svc = RAGService()
            mock_db = AsyncMock()

            result = await svc.retrieve_patterns(db=mock_db, diff_files=[])
            assert result == []
            mock_voyage.embed.assert_not_called()
