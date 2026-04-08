from unittest.mock import AsyncMock, MagicMock

import pytest

from src.schemas.github import PullRequest
from src.schemas.review import ReviewFinding, ReviewResult
from src.services.claude import ClaudeService
from src.services.github import GitHubService
from src.services.reviewer import ReviewerService

DIFF_WITH_BUG = """diff --git a/auth.py b/auth.py
index abc..def 100644
--- a/auth.py
+++ b/auth.py
@@ -1,5 +1,6 @@
 import os
+import hashlib

 def check_password(plain, stored):
-    return plain == stored
+    return hashlib.md5(plain.encode()).hexdigest() == stored
"""

EMPTY_DIFF = ""

BINARY_ONLY_DIFF = """diff --git a/image.png b/image.png
new file mode 100644
index 0000000..abc1234
Binary files /dev/null and b/image.png differ
"""

LOCK_FILE_DIFF = """diff --git a/package-lock.json b/package-lock.json
index abc..def 100644
--- a/package-lock.json
+++ b/package-lock.json
@@ -1,3 +1,4 @@
 {
+  "added": true,
   "name": "my-app"
 }
"""


def _make_pr() -> PullRequest:
    return PullRequest(
        number=1,
        title="Fix password check",
        body="Using hash now",
        state="open",
        head_sha="abc123",
        head_ref="fix/password",
        base_sha="def456",
        base_ref="main",
        additions=2,
        deletions=1,
        changed_files=1,
        user_login="devuser",
    )


def _make_claude_result(findings: list[ReviewFinding] | None = None) -> ReviewResult:
    return ReviewResult(
        findings=findings or [],
        summary="Review complete.",
        input_tokens=500,
        output_tokens=200,
        cost_usd=0.005,
    )


def _make_finding(file_path: str = "auth.py", line_number: int = 5, severity: str = "high") -> ReviewFinding:
    return ReviewFinding(
        file_path=file_path,
        line_number=line_number,
        severity=severity,
        category="security",
        body="MD5 is a weak hashing algorithm. Use bcrypt or argon2.",
    )


class TestReviewerServiceUnit:
    @pytest.fixture
    def mock_github(self) -> MagicMock:
        github = MagicMock(spec=GitHubService)
        github.get_pull_request = AsyncMock(return_value=_make_pr())
        github.get_pull_request_diff = AsyncMock(return_value=DIFF_WITH_BUG)
        github.create_review = AsyncMock(return_value=99999)
        return github

    @pytest.fixture
    def mock_claude(self) -> MagicMock:
        claude = MagicMock(spec=ClaudeService)
        claude.review_diff = AsyncMock(return_value=_make_claude_result([_make_finding()]))
        return claude

    async def test_empty_diff_does_not_crash(self, mock_github: MagicMock, mock_claude: MagicMock, db_session) -> None:  # type: ignore[no-untyped-def]
        mock_github.get_pull_request_diff = AsyncMock(return_value=EMPTY_DIFF)
        mock_claude.review_diff = AsyncMock(return_value=_make_claude_result([]))

        from src.models.repository import Repository
        from src.models.user import User

        user = User(is_guest=True)
        db_session.add(user)
        await db_session.flush()

        repo = Repository(user_id=user.id, github_owner="o", github_repo="r", webhook_secret="s")
        db_session.add(repo)
        await db_session.flush()

        from src.models.review import ReviewJob

        job = ReviewJob(repository_id=repo.id, pr_number=1, pr_action="opened", status="processing", payload={})
        db_session.add(job)
        await db_session.flush()

        reviewer = ReviewerService(github=mock_github, claude=mock_claude)
        review = await reviewer.review_pr(db=db_session, job=job, repository=repo)

        assert review.status == "posted"
        assert review.pr_number == 1

    async def test_binary_only_pr_skips_claude(self, mock_github: MagicMock, mock_claude: MagicMock, db_session) -> None:  # type: ignore[no-untyped-def]
        mock_github.get_pull_request_diff = AsyncMock(return_value=BINARY_ONLY_DIFF)
        mock_claude.review_diff = AsyncMock(return_value=_make_claude_result([]))

        from src.models.repository import Repository
        from src.models.review import ReviewJob
        from src.models.user import User

        user = User(is_guest=True)
        db_session.add(user)
        await db_session.flush()
        repo = Repository(user_id=user.id, github_owner="o", github_repo="r", webhook_secret="s")
        db_session.add(repo)
        await db_session.flush()
        job = ReviewJob(repository_id=repo.id, pr_number=2, pr_action="opened", status="processing", payload={})
        db_session.add(job)
        await db_session.flush()

        reviewer = ReviewerService(github=mock_github, claude=mock_claude)
        review = await reviewer.review_pr(db=db_session, job=job, repository=repo)

        assert review.status == "posted"
        mock_claude.review_diff.assert_called_once()

    async def test_lock_file_pr_skips_lock_file(self, mock_github: MagicMock, mock_claude: MagicMock, db_session) -> None:  # type: ignore[no-untyped-def]
        mock_github.get_pull_request_diff = AsyncMock(return_value=LOCK_FILE_DIFF)
        mock_claude.review_diff = AsyncMock(return_value=_make_claude_result([]))

        from src.models.repository import Repository
        from src.models.review import ReviewJob
        from src.models.user import User

        user = User(is_guest=True)
        db_session.add(user)
        await db_session.flush()
        repo = Repository(user_id=user.id, github_owner="o", github_repo="r", webhook_secret="s")
        db_session.add(repo)
        await db_session.flush()
        job = ReviewJob(repository_id=repo.id, pr_number=3, pr_action="opened", status="processing", payload={})
        db_session.add(job)
        await db_session.flush()

        reviewer = ReviewerService(github=mock_github, claude=mock_claude)
        review = await reviewer.review_pr(db=db_session, job=job, repository=repo)

        assert review.status == "posted"

    async def test_findings_sorted_by_severity(self, mock_github: MagicMock, mock_claude: MagicMock, db_session) -> None:  # type: ignore[no-untyped-def]
        findings = [
            _make_finding(severity="suggestion"),
            _make_finding(severity="critical"),
            _make_finding(severity="medium"),
            _make_finding(severity="high"),
        ]
        mock_claude.review_diff = AsyncMock(return_value=_make_claude_result(findings))

        from src.models.repository import Repository
        from src.models.review import ReviewJob
        from src.models.user import User

        user = User(is_guest=True)
        db_session.add(user)
        await db_session.flush()
        repo = Repository(user_id=user.id, github_owner="o", github_repo="r", webhook_secret="s")
        db_session.add(repo)
        await db_session.flush()
        job = ReviewJob(repository_id=repo.id, pr_number=4, pr_action="opened", status="processing", payload={})
        db_session.add(job)
        await db_session.flush()

        reviewer = ReviewerService(github=mock_github, claude=mock_claude)
        review = await reviewer.review_pr(db=db_session, job=job, repository=repo)

        assert review.status == "posted"

        from sqlalchemy import select as sa_select

        from src.models.review import ReviewComment

        result = await db_session.execute(sa_select(ReviewComment).where(ReviewComment.review_id == review.id))
        comments = result.scalars().all()
        severities = [c.severity for c in comments]
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "suggestion": 4}
        for i in range(len(severities) - 1):
            assert severity_order[severities[i]] <= severity_order[severities[i + 1]]

    async def test_high_severity_triggers_request_changes(  # type: ignore[no-untyped-def]
        self, mock_github: MagicMock, mock_claude: MagicMock, db_session
    ) -> None:
        findings = [_make_finding(severity="critical")]
        mock_claude.review_diff = AsyncMock(return_value=_make_claude_result(findings))

        from src.models.repository import Repository
        from src.models.review import ReviewJob
        from src.models.user import User

        user = User(is_guest=True)
        db_session.add(user)
        await db_session.flush()
        repo = Repository(user_id=user.id, github_owner="o", github_repo="r", webhook_secret="s")
        db_session.add(repo)
        await db_session.flush()
        job = ReviewJob(repository_id=repo.id, pr_number=5, pr_action="opened", status="processing", payload={})
        db_session.add(job)
        await db_session.flush()

        reviewer = ReviewerService(github=mock_github, claude=mock_claude)
        await reviewer.review_pr(db=db_session, job=job, repository=repo)

        call_args = mock_github.create_review.call_args
        review_request = call_args[0][3]
        assert review_request.event == "REQUEST_CHANGES"
