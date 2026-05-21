import time
from typing import TYPE_CHECKING

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewJob
from src.schemas.github import CreateReviewRequest, PullRequest, ReviewCommentRequest
from src.schemas.review import ReviewFinding, ReviewResult
from src.services.claude import ClaudeService
from src.services.github import GitHubAPIError, GitHubService
from src.utils.diff_parser import DiffFile, FileStatus, find_position_for_line, parse_diff, should_skip_file

if TYPE_CHECKING:
    from anthropic import AsyncAnthropic

    from src.services.rag import RAGService

logger = structlog.get_logger()

MAX_DIFF_BYTES = 100_000
MAX_FILES = 50

_PR_SUMMARY_INPUT_COST = 0.25
_PR_SUMMARY_OUTPUT_COST = 1.25


def _chunk_diff_files(diff_files: list[DiffFile]) -> list[list[DiffFile]]:
    chunks: list[list[DiffFile]] = []
    current_chunk: list[DiffFile] = []
    current_size = 0

    for diff_file in diff_files:
        file_size = sum(len(line.content) for hunk in diff_file.hunks for line in hunk.lines)
        if current_size + file_size > MAX_DIFF_BYTES and current_chunk:
            chunks.append(current_chunk)
            current_chunk = [diff_file]
            current_size = file_size
        else:
            current_chunk.append(diff_file)
            current_size += file_size

    if current_chunk:
        chunks.append(current_chunk)

    return chunks or [[]]


def _map_finding_to_github_comment(finding: ReviewFinding, diff_files: list[DiffFile]) -> ReviewCommentRequest | None:
    target = next((f for f in diff_files if f.path == finding.file_path), None)
    if target is None:
        return None

    position = find_position_for_line(target, finding.line_number, finding.side)

    if position is not None:
        return ReviewCommentRequest(
            path=finding.file_path,
            position=position,
            side=finding.side,
            body=finding.body,
        )

    hunk_lines = [line for hunk in target.hunks for line in hunk.lines]
    if not hunk_lines:
        return None

    closest = min(
        (line for line in hunk_lines if line.new_line_number is not None),
        key=lambda ln: abs((ln.new_line_number or 0) - finding.line_number),
        default=None,
    )
    if closest is None or closest.position == 0:
        return None

    return ReviewCommentRequest(
        path=finding.file_path,
        position=closest.position,
        side="RIGHT",
        body=finding.body,
    )


def _build_overflow_comment(total_files: int, reviewed_files: int) -> str:
    skipped = total_files - reviewed_files
    return (
        f"## Review Scope Notice\n\n"
        f"This PR touches **{total_files} files**, which exceeds the review limit of {MAX_FILES} files. "
        f"Reviewed the first **{reviewed_files} files**. "
        f"**{skipped} files were skipped.** Consider splitting large PRs for full coverage."
    )


class ReviewerService:
    def __init__(
        self,
        github: GitHubService,
        claude: ClaudeService,
        rag: "RAGService | None" = None,
        anthropic_client: "AsyncAnthropic | None" = None,
    ) -> None:
        self._github = github
        self._claude = claude
        self._rag = rag
        self._anthropic = anthropic_client

    async def _post_pr_summary(self, owner: str, repo: str, pr: PullRequest, diff_files: list[DiffFile]) -> None:
        from src.services.agent.prompts.pr_summary import SYSTEM_PROMPT, build_prompt, build_risk_context

        try:
            commit_messages = await self._github.get_commits(owner, repo, pr.number)
        except Exception:
            commit_messages = []

        if self._anthropic is not None:
            try:
                user_content = build_prompt(pr, diff_files, commit_messages)
                response = await self._anthropic.messages.create(
                    model="claude-haiku-4-20250514",
                    max_tokens=1024,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": user_content}],
                )
                first = response.content[0] if response.content else None
                summary_body = first.text if first is not None and hasattr(first, "text") else ""
            except Exception:
                score, level = build_risk_context(pr, diff_files)
                summary_body = f"## PR Summary\n\nRisk Assessment: **{level}** ({score}/100)\n\n+{pr.additions} −{pr.deletions} across {pr.changed_files} files."
        else:
            score, level = build_risk_context(pr, diff_files)
            summary_body = f"## PR Summary\n\nRisk Assessment: **{level}** ({score}/100)\n\n+{pr.additions} −{pr.deletions} across {pr.changed_files} files."

        try:
            await self._github.post_issue_comment(owner, repo, pr.number, summary_body)
        except Exception:
            logger.warning("pr_summary_post_failed", pr=pr.number)

    async def review_pr(
        self,
        db: AsyncSession,
        job: ReviewJob,
        repository: Repository,
    ) -> Review:
        start_time = time.monotonic()
        log = logger.bind(job_id=str(job.id), pr=job.pr_number, repo=f"{repository.github_owner}/{repository.github_repo}")

        log.info("fetching_pr_data")
        pr = await self._github.get_pull_request(repository.github_owner, repository.github_repo, job.pr_number)

        last_review: Review | None = None
        if job.pr_action == "synchronize":
            last_review_result = await db.execute(
                select(Review)
                .where(Review.repository_id == repository.id, Review.pr_number == job.pr_number)
                .order_by(Review.created_at.desc())
                .limit(1)
            )
            last_review = last_review_result.scalar_one_or_none()

        if last_review is not None and last_review.head_sha and last_review.head_sha != pr.head_sha:
            log.info("incremental_review", base_sha=last_review.head_sha, head_sha=pr.head_sha)
            try:
                raw_diff = await self._github.get_compare_diff(
                    repository.github_owner, repository.github_repo, last_review.head_sha, pr.head_sha
                )
            except Exception:
                log.warning("incremental_diff_failed_falling_back")
                raw_diff = await self._github.get_pull_request_diff(
                    repository.github_owner, repository.github_repo, job.pr_number
                )
        else:
            raw_diff = await self._github.get_pull_request_diff(repository.github_owner, repository.github_repo, job.pr_number)

        all_diff_files = parse_diff(raw_diff)
        reviewable = [
            f for f in all_diff_files if not should_skip_file(f.path) and not f.is_binary and f.status != FileStatus.BINARY
        ]

        overflow = len(reviewable) > MAX_FILES
        diff_files = reviewable[:MAX_FILES]

        log.info("diff_parsed", total_files=len(all_diff_files), reviewable=len(reviewable), reviewing=len(diff_files))

        await self._post_pr_summary(repository.github_owner, repository.github_repo, pr, diff_files)

        review = Review(
            job_id=job.id,
            repository_id=repository.id,
            pr_number=job.pr_number,
            summary=None,
            status="running",
            cost_usd=0,
            input_tokens=0,
            output_tokens=0,
            duration_ms=0,
            head_sha=pr.head_sha,
            input_snapshot={
                "pr_title": pr.title,
                "pr_body": pr.body or "",
                "raw_diff": raw_diff,
            },
        )
        db.add(review)
        await db.flush()

        chunks = _chunk_diff_files(diff_files)
        all_findings: list[ReviewFinding] = []
        total_input_tokens = 0
        total_output_tokens = 0
        total_cost = 0.0
        total_original_count = 0
        total_filtered_count = 0
        summaries: list[str] = []

        for i, chunk in enumerate(chunks):
            log.info("reviewing_chunk", chunk=i + 1, total_chunks=len(chunks), files=len(chunk))
            result: ReviewResult = await self._claude.review_diff(
                pr, chunk, db=db, repository_id=repository.id, review_id=review.id
            )
            all_findings.extend(result.findings)
            total_input_tokens += result.input_tokens
            total_output_tokens += result.output_tokens
            total_cost += result.cost_usd
            total_original_count += result.original_finding_count
            total_filtered_count += result.filtered_finding_count
            summaries.append(result.summary)

        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "suggestion": 4}
        all_findings.sort(key=lambda f: severity_order.get(f.severity, 99))

        if last_review is not None:
            prev_reviews_result = await db.execute(
                select(Review)
                .options(selectinload(Review.comments))
                .where(Review.repository_id == repository.id, Review.pr_number == job.pr_number)
            )
            prev_reviews = prev_reviews_result.scalars().all()
            existing_keys: set[tuple[str, int, str]] = set()
            for prev in prev_reviews:
                for c in prev.comments:
                    existing_keys.add((c.file_path, c.line_number, c.category))
            before = len(all_findings)
            all_findings = [
                f for f in all_findings
                if (f.file_path, f.line_number, f.category) not in existing_keys
            ]
            deduped = before - len(all_findings)
            if deduped:
                log.info("incremental_dedup", removed=deduped, remaining=len(all_findings))

        github_comments: list[ReviewCommentRequest] = []
        for finding in all_findings:
            comment = _map_finding_to_github_comment(finding, diff_files)
            if comment:
                github_comments.append(comment)

        summary_text = "\n\n---\n\n".join(summaries)

        review_body_parts = ["## AI Code Review\n"]
        if all_findings:
            severity_counts: dict[str, int] = {}
            for f in all_findings:
                severity_counts[f.severity] = severity_counts.get(f.severity, 0) + 1
            sorted_counts = sorted(severity_counts.items(), key=lambda x: severity_order.get(x[0], 99))
            counts_str = " | ".join(f"**{s}**: {c}" for s, c in sorted_counts)
            review_body_parts.append(f"**Findings:** {counts_str}\n")
        review_body_parts.append(summary_text)

        if overflow:
            review_body_parts.append(_build_overflow_comment(len(reviewable), len(diff_files)))

        review_body = "\n\n".join(review_body_parts)

        event = "REQUEST_CHANGES" if any(f.severity in ("critical", "high") for f in all_findings) else "COMMENT"

        review_request = CreateReviewRequest(
            body=review_body,
            event=event,
            comments=github_comments,
        )

        log.info("posting_github_review", comments=len(github_comments), review_event=event)
        try:
            github_review_id = await self._github.create_review(
                repository.github_owner,
                repository.github_repo,
                job.pr_number,
                review_request,
                pr.head_sha,
            )
        except GitHubAPIError as e:
            if e.status_code == 422 and "own pull request" in e.message:
                review_request = CreateReviewRequest(
                    body=review_body,
                    event="COMMENT",
                    comments=github_comments,
                )
                github_review_id = await self._github.create_review(
                    repository.github_owner,
                    repository.github_repo,
                    job.pr_number,
                    review_request,
                    pr.head_sha,
                )
            else:
                raise

        duration_ms = int((time.monotonic() - start_time) * 1000)

        review.summary = summary_text
        review.status = "posted"
        review.github_review_id = github_review_id
        review.cost_usd = total_cost
        review.input_tokens = total_input_tokens
        review.output_tokens = total_output_tokens
        review.duration_ms = duration_ms
        review.original_finding_count = total_original_count or None
        review.filtered_finding_count = total_filtered_count or None
        await db.flush()

        for finding in all_findings:
            db.add(
                ReviewComment(
                    review_id=review.id,
                    file_path=finding.file_path,
                    line_number=finding.line_number,
                    side=finding.side,
                    body=finding.body,
                    severity=finding.severity,
                    category=finding.category,
                    confidence_score=finding.confidence_score,
                )
            )
        await db.flush()
        await db.commit()

        if self._rag is not None:
            await self._rag.store_findings(
                db=db,
                review_id=review.id,
                repository_id=repository.id,
                findings=all_findings,
                diff_files=diff_files,
            )
            try:
                await db.commit()
            except Exception:
                await db.rollback()

        log.info(
            "review_complete",
            github_review_id=github_review_id,
            findings=len(all_findings),
            comments_posted=len(github_comments),
            cost_usd=round(total_cost, 6),
            duration_ms=duration_ms,
        )

        return review
