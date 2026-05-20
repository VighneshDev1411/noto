import anthropic
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.schemas.github import PullRequest
from src.schemas.review import ReviewFinding, ReviewResult
from src.utils.diff_parser import DiffFile, FileStatus

logger = structlog.get_logger()

CLAUDE_INPUT_COST_PER_MILLION = 3.0
CLAUDE_OUTPUT_COST_PER_MILLION = 15.0

REVIEW_TOOLS: list[anthropic.types.ToolParam] = [
    {
        "name": "post_review_comment",
        "description": "Post a review comment on a specific line of the pull request diff.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path of the file being commented on.",
                },
                "line_number": {
                    "type": "integer",
                    "description": "The line number in the new file (right side of diff) where the comment applies.",
                },
                "severity": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "suggestion"],
                    "description": "Severity level of the finding.",
                },
                "category": {
                    "type": "string",
                    "enum": ["security", "bug", "style", "performance"],
                    "description": "Category of the finding.",
                },
                "body": {
                    "type": "string",
                    "description": "The review comment body in Markdown. Be specific and actionable.",
                },
            },
            "required": ["file_path", "line_number", "severity", "category", "body"],
        },
    },
    {
        "name": "suggest_code_fix",
        "description": "Post a finding with a one-click code suggestion the developer can apply directly on GitHub. Use when you have a clear, specific replacement for the flagged code.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path of the file being commented on.",
                },
                "line_number": {
                    "type": "integer",
                    "description": "The line number in the new file (right side of diff) where the fix applies.",
                },
                "severity": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "suggestion"],
                    "description": "Severity level of the finding.",
                },
                "category": {
                    "type": "string",
                    "enum": ["security", "bug", "style", "performance"],
                    "description": "Category of the finding.",
                },
                "body": {
                    "type": "string",
                    "description": "Explanation of what the problem is and why the suggested fix is correct.",
                },
                "suggested_code": {
                    "type": "string",
                    "description": "The replacement code for the flagged line(s). Omit surrounding context — only the lines to replace.",
                },
            },
            "required": ["file_path", "line_number", "severity", "category", "body", "suggested_code"],
        },
    },
]

SYSTEM_PROMPT = """You are an expert code reviewer with deep knowledge of software engineering best practices, security vulnerabilities, performance optimization, and code quality.

Your task is to review pull request diffs and identify real, actionable issues. You will be given changed files and should focus on:

**Critical / High severity:**
- Security vulnerabilities (OWASP Top 10: injection, XSS, auth flaws, IDOR, etc.)
- Logic bugs that cause incorrect behavior or data corruption
- Null/None dereferences and unhandled error conditions
- Race conditions and concurrency issues
- Hardcoded secrets or credentials

**Medium severity:**
- Performance problems (N+1 queries, unnecessary loops, missing indexes)
- Resource leaks (unclosed connections, files, sockets)
- Error handling that swallows exceptions silently
- Off-by-one errors

**Low / Suggestion:**
- Code complexity that should be simplified
- Naming that reduces clarity
- Dead code or unused imports

**Do NOT comment on:**
- Purely stylistic preferences when a linter handles it
- Things that are clearly intentional design choices
- Lines you cannot see the full context for
- Trivial whitespace or formatting issues

For each issue, use the `post_review_comment` tool. Be specific: explain what the problem is, why it matters, and suggest a fix. Use Markdown code blocks for code suggestions.

After posting all comments, provide a brief overall summary of the PR quality and main concerns."""


def _build_review_prompt(pr: PullRequest, diff_files: list[DiffFile]) -> str:
    parts = [
        f"## Pull Request: {pr.title}",
        f"**Author:** {pr.user_login}",
        f"**Branch:** `{pr.head_ref}` → `{pr.base_ref}`",
        f"**Changes:** +{pr.additions} -{pr.deletions} across {pr.changed_files} files",
        "",
        f"**Description:**\n{pr.body or 'No description provided.'}",
        "",
        "## Changed Files",
        "",
    ]

    for diff_file in diff_files:
        if diff_file.is_binary or diff_file.status == FileStatus.BINARY:
            continue

        parts.append(f"### `{diff_file.path}` ({diff_file.status.value})")

        if diff_file.old_path:
            parts.append(f"*Renamed from `{diff_file.old_path}`*")

        for hunk in diff_file.hunks:
            parts.append(f"\n```diff\n@@ -{hunk.old_start},{hunk.old_count} +{hunk.new_start},{hunk.new_count} @@")
            for line in hunk.lines:
                prefix = {"add": "+", "delete": "-", "context": " "}[line.type.value]
                line_info = f"[L{line.new_line_number or line.old_line_number}]"
                parts.append(f"{prefix}{line_info} {line.content}")
            parts.append("```\n")

    return "\n".join(parts)


class ClaudeService:
    def __init__(self) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._agent: object = None

    def _get_agent(self) -> object:
        if self._agent is None:
            from src.services.agent.service import AgentService
            from src.services.rag import RAGService

            self._agent = AgentService(rag_service=RAGService())
        return self._agent

    async def review_diff(
        self,
        pr: PullRequest,
        diff_files: list[DiffFile],
        db: AsyncSession | None = None,
        repository_id: object = None,
        review_id: object = None,
    ) -> ReviewResult:
        if settings.AGENT_ENABLED:
            import uuid as _uuid

            from src.services.agent.service import AgentService

            agent = self._get_agent()
            if isinstance(agent, AgentService):
                rid = repository_id if isinstance(repository_id, _uuid.UUID) else None
                review_uuid = review_id if isinstance(review_id, _uuid.UUID) else None
                return await agent.run_review(
                    pr=pr,
                    diff_files=diff_files,
                    db=db,
                    repository_id=rid,
                    review_id=review_uuid,
                )
        prompt = _build_review_prompt(pr, diff_files)

        response = await self._client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=settings.CLAUDE_MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=REVIEW_TOOLS,
            messages=[{"role": "user", "content": prompt}],
        )

        findings: list[ReviewFinding] = []
        summary_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name in ("post_review_comment", "suggest_code_fix"):
                try:
                    input_data = block.input
                    file_path = str(input_data.get("file_path", "")).strip()
                    raw_line = input_data.get("line_number", 0)
                    line_number = int(raw_line) if isinstance(raw_line, (int, float, str)) else 0
                    body = str(input_data.get("body", "")).strip()

                    if not file_path or line_number <= 0 or not body:
                        logger.warning("invalid_tool_call_missing_fields", input=input_data)
                        continue

                    if block.name == "suggest_code_fix":
                        suggested_code = str(input_data.get("suggested_code", "")).strip()
                        if suggested_code:
                            body = f"{body}\n\n```suggestion\n{suggested_code}\n```"

                    finding = ReviewFinding(
                        file_path=file_path,
                        line_number=line_number,
                        severity=str(input_data.get("severity", "low")),
                        category=str(input_data.get("category", "bug")),
                        body=body,
                    )
                    findings.append(finding)
                except Exception as e:
                    logger.warning("invalid_tool_call", error=str(e), input=block.input)

            elif block.type == "text" and block.text.strip():
                summary_parts.append(block.text.strip())

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost_usd = (input_tokens * CLAUDE_INPUT_COST_PER_MILLION + output_tokens * CLAUDE_OUTPUT_COST_PER_MILLION) / 1_000_000

        logger.info(
            "claude_review_complete",
            findings=len(findings),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=round(cost_usd, 6),
        )

        return ReviewResult(
            findings=findings,
            summary="\n\n".join(summary_parts) or "Review complete.",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd,
        )
