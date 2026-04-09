from src.schemas.github import PullRequest
from src.services.agent.prompts.pr_summary import build_prompt, build_risk_context
from src.utils.diff_parser import DiffFile, FileStatus


def _make_pr(additions: int = 100, deletions: int = 20, changed_files: int = 5) -> PullRequest:
    return PullRequest(
        number=1,
        title="Refactor auth",
        body="Moves auth logic to a dedicated service",
        state="open",
        head_sha="abc123",
        head_ref="feat/auth",
        base_sha="def456",
        base_ref="main",
        additions=additions,
        deletions=deletions,
        changed_files=changed_files,
        user_login="dev",
    )


def _make_diff_file(path: str) -> DiffFile:
    return DiffFile(path=path, status=FileStatus.MODIFIED, hunks=[])


class TestRiskScoring:
    def test_small_pr_is_low_risk(self) -> None:
        pr = _make_pr(additions=10, deletions=5, changed_files=2)
        diff_files = [_make_diff_file("src/utils.py")]
        score, level = build_risk_context(pr, diff_files)
        assert level == "LOW"
        assert score <= 30

    def test_large_pr_with_no_tests_is_high_risk(self) -> None:
        pr = _make_pr(additions=400, deletions=100, changed_files=20)
        diff_files = [_make_diff_file("src/service.py"), _make_diff_file("src/routes.py")]
        score, level = build_risk_context(pr, diff_files)
        assert level in ("MEDIUM", "HIGH")
        assert score > 30

    def test_config_file_raises_score(self) -> None:
        pr = _make_pr(additions=5, deletions=2, changed_files=1)
        files_without_config = [_make_diff_file("src/app.py")]
        files_with_config = [_make_diff_file("src/app.py"), _make_diff_file("config.yaml")]
        score_without, _ = build_risk_context(pr, files_without_config)
        score_with, _ = build_risk_context(pr, files_with_config)
        assert score_with > score_without

    def test_test_files_reduce_score(self) -> None:
        pr = _make_pr(additions=100, deletions=30, changed_files=5)
        files_no_tests = [_make_diff_file("src/service.py")]
        files_with_tests = [_make_diff_file("src/service.py"), _make_diff_file("tests/test_service.py")]
        score_no_tests, _ = build_risk_context(pr, files_no_tests)
        score_with_tests, _ = build_risk_context(pr, files_with_tests)
        assert score_with_tests < score_no_tests

    def test_infra_files_raise_score(self) -> None:
        pr = _make_pr(additions=10, deletions=2, changed_files=1)
        files_no_infra = [_make_diff_file("src/app.py")]
        files_with_infra = [_make_diff_file("src/app.py"), _make_diff_file(".github/workflows/ci.yml")]
        score_no_infra, _ = build_risk_context(pr, files_no_infra)
        score_with_infra, _ = build_risk_context(pr, files_with_infra)
        assert score_with_infra > score_no_infra

    def test_score_capped_at_100(self) -> None:
        pr = _make_pr(additions=10000, deletions=5000, changed_files=100)
        diff_files = [
            _make_diff_file("docker-compose.yml"),
            _make_diff_file("config.yaml"),
            _make_diff_file(".env"),
        ]
        score, _ = build_risk_context(pr, diff_files)
        assert score <= 100


class TestBuildPrompt:
    def test_includes_risk_level(self) -> None:
        pr = _make_pr()
        diff_files = [_make_diff_file("src/app.py")]
        commit_messages = ["fix: patch auth bypass", "refactor: move token validation"]
        prompt = build_prompt(pr, diff_files, commit_messages)
        assert "LOW" in prompt or "MEDIUM" in prompt or "HIGH" in prompt

    def test_includes_commit_messages(self) -> None:
        pr = _make_pr()
        diff_files = []
        commit_messages = ["feat: add OAuth flow"]
        prompt = build_prompt(pr, diff_files, commit_messages)
        assert "add OAuth flow" in prompt

    def test_handles_empty_commits(self) -> None:
        pr = _make_pr()
        prompt = build_prompt(pr, [], [])
        assert "no commits" in prompt.lower() or "(no commits)" in prompt
