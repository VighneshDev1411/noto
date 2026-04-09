from src.schemas.github import PullRequest
from src.utils.diff_parser import DiffFile

SYSTEM_PROMPT = """You are a senior engineering lead reviewing a pull request. Your job is to write a concise, factual PR summary for the team.

Output a structured Markdown comment with exactly these sections:

## PR Summary
One paragraph describing what changed, written in plain English. Infer the "why" from commit messages and PR description. Focus on the intent, not the implementation details.

## Risk Assessment: {LEVEL} ({SCORE}/100)
One sentence explaining the primary risk driver.

## Risk Factors
Bullet list of concrete risk signals (e.g. "No test files modified", "Touches authentication middleware", "450 lines changed across 12 files").

## Areas Needing Human Attention
2–4 bullets calling out the highest-stakes parts of this PR that a human reviewer should focus on.

---
Keep each section tight. No padding. No hedging. No "I noticed" or "It appears"."""


_CONFIG_EXTENSIONS = {".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env", ".json"}
_INFRA_PATHS = ("docker", "k8s", "helm", "terraform", ".github", "alembic", "migrations", "nginx", "ansible")
_TEST_PATHS = ("test", "spec", "tests", "specs")


def _compute_risk_score(pr: PullRequest, diff_files: list[DiffFile]) -> tuple[int, list[str]]:
    factors: list[str] = []
    score = 0.0

    score += min(pr.additions + pr.deletions, 500) * 0.08
    score += min(pr.changed_files, 30) * 1.5

    has_tests = any(any(p in f.path.lower() for p in _TEST_PATHS) for f in diff_files)
    has_config = any(any(f.path.endswith(ext) for ext in _CONFIG_EXTENSIONS) for f in diff_files)
    has_infra = any(any(p in f.path.lower() for p in _INFRA_PATHS) for f in diff_files)

    if has_config:
        score += 20
        factors.append("Config or environment files modified")
    if has_infra:
        score += 15
        factors.append("Infrastructure or migration files modified")
    if not has_tests:
        score += 15
        factors.append("No test files modified")
    else:
        factors.append("Test files included")

    factors.append(f"{pr.additions + pr.deletions} lines changed across {pr.changed_files} files")

    capped = min(100, int(score))
    return capped, factors


def _risk_level(score: int) -> str:
    if score <= 30:
        return "LOW"
    if score <= 65:
        return "MEDIUM"
    return "HIGH"


def build_prompt(pr: PullRequest, diff_files: list[DiffFile], commit_messages: list[str]) -> str:
    score, factors = _compute_risk_score(pr, diff_files)
    level = _risk_level(score)
    file_list = "\n".join(f"- {f.path} ({f.status.value})" for f in diff_files[:40])
    commits = "\n".join(f"- {m}" for m in commit_messages[:20])

    return (
        f"PR: {pr.title}\n"
        f"Author: {pr.user_login}\n"
        f"Branch: {pr.head_ref} → {pr.base_ref}\n"
        f"Changes: +{pr.additions} -{pr.deletions} across {pr.changed_files} files\n\n"
        f"Description:\n{pr.body or 'No description provided.'}\n\n"
        f"Commits:\n{commits or '(no commits)'}\n\n"
        f"Changed files:\n{file_list or '(no files)'}\n\n"
        f"Pre-computed risk: {level} ({score}/100)\n"
        f"Risk factors: {'; '.join(factors)}\n\n"
        f"Write the PR summary using the format from your instructions. "
        f"Use the pre-computed risk level and score exactly as given."
    )


def build_risk_context(pr: PullRequest, diff_files: list[DiffFile]) -> tuple[int, str]:
    score, _ = _compute_risk_score(pr, diff_files)
    return score, _risk_level(score)
