import uuid

from arq import create_pool
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.deps import get_current_user
from src.config import settings
from src.database import get_db
from src.models.agent_span import AgentSpan
from src.models.autofix import AutoFixPR
from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewFeedback
from src.models.user import User
from src.schemas.autofix import AutoFixResponse, AutoFixStatusResponse
from src.schemas.replay import FindingChange, ReplayResponse
from src.schemas.review import ReviewCommentResponse, ReviewResponse
from src.schemas.trace import SpanDTO, TraceResponse
from src.services.github import GitHubService
from src.services.suggestion import apply_suggestion, parse_suggestion
from src.utils.diff_parser import parse_diff

router = APIRouter()


@router.get("/reviews", response_model=list[ReviewResponse])
async def list_reviews(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 20,
    offset: int = 0,
) -> list[ReviewResponse]:
    repo_ids_result = await db.execute(
        select(Repository.id).where(Repository.user_id == current_user.id)
    )
    repo_ids = [r for (r,) in repo_ids_result.all()]

    if not repo_ids:
        return []

    result = await db.execute(
        select(Review)
        .options(selectinload(Review.comments))
        .where(Review.repository_id.in_(repo_ids))
        .order_by(Review.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    reviews = result.scalars().all()
    return [ReviewResponse.model_validate(r) for r in reviews]


@router.get("/reviews/{review_id}", response_model=ReviewResponse)
async def get_review(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReviewResponse:
    result = await db.execute(select(Review).options(selectinload(Review.comments)).where(Review.id == review_id))
    review = result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return ReviewResponse.model_validate(review)


@router.get("/reviews/{review_id}/trace", response_model=TraceResponse)
async def get_review_trace(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TraceResponse:
    review_result = await db.execute(select(Review).where(Review.id == review_id))
    review = review_result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    spans_result = await db.execute(
        select(AgentSpan).where(AgentSpan.review_id == review_id).order_by(AgentSpan.started_at.asc())
    )
    spans = spans_result.scalars().all()

    total_input = sum(s.input_tokens for s in spans)
    total_output = sum(s.output_tokens for s in spans)
    total_cost = sum(float(s.cost_usd) for s in spans)
    total_duration = review.duration_ms or sum(s.duration_ms for s in spans)

    return TraceResponse(
        review_id=review_id,
        total_duration_ms=int(total_duration),
        total_cost_usd=float(total_cost),
        total_input_tokens=int(total_input),
        total_output_tokens=int(total_output),
        spans=[SpanDTO.model_validate(s) for s in spans],
    )


@router.get("/reviews/{review_id}/diff")
async def get_review_diff(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    result = await db.execute(
        select(Review).options(selectinload(Review.comments)).where(Review.id == review_id)
    )
    review = result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    repo_result = await db.execute(select(Repository).where(Repository.id == review.repository_id))
    repository = repo_result.scalar_one_or_none()
    if repository is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    github = GitHubService()
    try:
        raw_diff = await github.get_pull_request_diff(
            repository.github_owner, repository.github_repo, review.pr_number
        )
    finally:
        await github.close()

    diff_files = parse_diff(raw_diff)

    comments_by_path: dict[str, list[dict[str, object]]] = {}
    for c in review.comments:
        rc = ReviewCommentResponse.model_validate(c)
        comments_by_path.setdefault(c.file_path, []).append(rc.model_dump())

    files = []
    for df in diff_files:
        hunks = []
        for hunk in df.hunks:
            lines = []
            for line in hunk.lines:
                lines.append({
                    "type": line.type.value,
                    "content": line.content,
                    "old_line": line.old_line_number,
                    "new_line": line.new_line_number,
                })
            hunks.append({
                "old_start": hunk.old_start,
                "new_start": hunk.new_start,
                "lines": lines,
            })
        files.append({
            "path": df.path,
            "status": df.status.value,
            "hunks": hunks,
            "findings": comments_by_path.get(df.path, []),
        })

    return {"files": files}


@router.post("/reviews/{review_id}/comments/{comment_id}/apply-fix")
async def apply_fix(
    review_id: uuid.UUID,
    comment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    result = await db.execute(
        select(ReviewComment).where(ReviewComment.id == comment_id, ReviewComment.review_id == review_id)
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")

    suggestion = parse_suggestion(comment.body)
    if suggestion is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No suggestion found in comment")

    review_result = await db.execute(select(Review).where(Review.id == review_id))
    review = review_result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    repo_result = await db.execute(select(Repository).where(Repository.id == review.repository_id))
    repository = repo_result.scalar_one_or_none()
    if repository is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    github = GitHubService()
    try:
        pr = await github.get_pull_request(
            repository.github_owner, repository.github_repo, review.pr_number
        )
        commit_sha = await apply_suggestion(
            github=github,
            owner=repository.github_owner,
            repo=repository.github_repo,
            branch=pr.head_ref,
            file_path=comment.file_path,
            line_number=comment.line_number,
            suggestion_code=suggestion,
        )
    finally:
        await github.close()

    return {"commit_sha": commit_sha, "status": "applied"}


@router.post("/reviews/{review_id}/auto-fix", response_model=AutoFixResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_autofix(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutoFixResponse:
    result = await db.execute(select(Review).where(Review.id == review_id))
    review = result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    repo_result = await db.execute(
        select(Repository).where(Repository.id == review.repository_id, Repository.user_id == current_user.id)
    )
    repository = repo_result.scalar_one_or_none()
    if repository is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    existing = await db.execute(
        select(AutoFixPR).where(
            AutoFixPR.review_id == review_id,
            AutoFixPR.status.in_(["pending", "creating"]),
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Auto-fix already in progress")

    autofix = AutoFixPR(
        review_id=review.id,
        repository_id=repository.id,
        source_pr_number=review.pr_number,
        fix_branch=f"autofix/pr-{review.pr_number}-pending",
        status="pending",
    )
    db.add(autofix)
    await db.flush()
    await db.commit()

    from src.workers.settings import parse_redis_url
    redis = await create_pool(parse_redis_url(settings.REDIS_URL))
    await redis.enqueue_job("create_autofix_pr", str(autofix.id))
    await redis.close()  # type: ignore[union-attr]

    return AutoFixResponse.model_validate(autofix)


@router.post("/reviews/{review_id}/replay", response_model=ReplayResponse)
async def replay_review(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReplayResponse:
    import time

    from src.schemas.github import PullRequest
    from src.services.agent.service import AgentService
    from src.services.rag import RAGService

    result = await db.execute(
        select(Review).options(selectinload(Review.comments)).where(Review.id == review_id)
    )
    original = result.scalar_one_or_none()
    if original is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    repo_result = await db.execute(
        select(Repository).where(Repository.id == original.repository_id, Repository.user_id == current_user.id)
    )
    repository = repo_result.scalar_one_or_none()
    if repository is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your review")

    snapshot = original.input_snapshot
    if not snapshot or "raw_diff" not in snapshot:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Replay not available — this review has no input snapshot.",
        )

    diff_files = parse_diff(snapshot["raw_diff"])
    pr = PullRequest(
        number=original.pr_number,
        title=snapshot.get("pr_title", ""),
        body=snapshot.get("pr_body", ""),
        state="open",
        head_sha=original.head_sha or "replay",
        head_ref="replay",
        base_sha="base",
        base_ref="main",
        additions=0,
        deletions=0,
        changed_files=len(diff_files),
        user_login="replay",
    )

    replay_review = Review(
        repository_id=original.repository_id,
        pr_number=original.pr_number,
        summary=None,
        status="running",
        cost_usd=0,
        input_tokens=0,
        output_tokens=0,
        duration_ms=0,
        head_sha=original.head_sha,
        input_snapshot=snapshot,
    )
    db.add(replay_review)
    await db.flush()

    start_ms = time.monotonic()
    rag = RAGService(db)
    agent = AgentService(rag_service=rag)
    agent_result = await agent.run_review(
        pr=pr,
        diff_files=diff_files,
        db=db,
        repository_id=original.repository_id,
        review_id=replay_review.id,
    )
    duration_ms = int((time.monotonic() - start_ms) * 1000)

    replay_review.summary = agent_result.summary
    replay_review.status = "completed"
    replay_review.cost_usd = agent_result.cost_usd
    replay_review.input_tokens = agent_result.input_tokens
    replay_review.output_tokens = agent_result.output_tokens
    replay_review.duration_ms = duration_ms
    replay_review.original_finding_count = agent_result.original_finding_count
    replay_review.filtered_finding_count = agent_result.filtered_finding_count

    for finding in agent_result.findings:
        db.add(
            ReviewComment(
                review_id=replay_review.id,
                file_path=finding.file_path,
                line_number=finding.line_number,
                side=finding.side,
                body=finding.body,
                severity=finding.severity,
                category=finding.category,
                confidence_score=finding.confidence_score,
            )
        )
    await db.commit()
    await db.refresh(replay_review)

    old_findings = original.comments
    new_findings = agent_result.findings
    line_tol = 2

    matched_old: set[int] = set()
    matched_new: set[int] = set()
    changes: list[FindingChange] = []

    for oi, old in enumerate(old_findings):
        for ni, new in enumerate(new_findings):
            if ni in matched_new:
                continue
            if old.file_path != new.file_path:
                continue
            if old.category.lower() != new.category.lower():
                continue
            if abs(old.line_number - new.line_number) > line_tol:
                continue
            matched_old.add(oi)
            matched_new.add(ni)
            changes.append(FindingChange(
                status="kept",
                file_path=old.file_path,
                line_number=old.line_number,
                severity=old.severity,
                category=old.category,
                body=old.body,
            ))
            break

    for oi, old in enumerate(old_findings):
        if oi not in matched_old:
            changes.append(FindingChange(
                status="dropped",
                file_path=old.file_path,
                line_number=old.line_number,
                severity=old.severity,
                category=old.category,
                body=old.body,
            ))

    for ni, new in enumerate(new_findings):
        if ni not in matched_new:
            changes.append(FindingChange(
                status="added",
                file_path=new.file_path,
                line_number=new.line_number,
                severity=new.severity,
                category=new.category,
                body=new.body,
            ))

    kept = sum(1 for c in changes if c.status == "kept")
    added = sum(1 for c in changes if c.status == "added")
    dropped = sum(1 for c in changes if c.status == "dropped")

    return ReplayResponse(
        replay_review_id=replay_review.id,
        original_finding_count=len(old_findings),
        new_finding_count=len(new_findings),
        kept=kept,
        added=added,
        dropped=dropped,
        cost_usd=agent_result.cost_usd,
        duration_ms=duration_ms,
        changes=changes,
    )


class FeedbackRequest(BaseModel):
    signal: str


@router.post("/reviews/{review_id}/comments/{comment_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def submit_feedback(
    review_id: uuid.UUID,
    comment_id: uuid.UUID,
    body: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    valid_signals = {"accepted", "false_positive", "fixed", "dismissed"}
    if body.signal not in valid_signals:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid signal")

    result = await db.execute(
        select(ReviewComment).where(ReviewComment.id == comment_id, ReviewComment.review_id == review_id)
    )
    comment = result.scalar_one_or_none()
    if comment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")

    review_result = await db.execute(select(Review).where(Review.id == review_id))
    review = review_result.scalar_one_or_none()
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    existing = await db.execute(
        select(ReviewFeedback).where(
            ReviewFeedback.review_comment_id == comment_id,
            ReviewFeedback.review_id == review_id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Feedback already submitted")

    db.add(
        ReviewFeedback(
            review_comment_id=comment.id,
            review_id=review.id,
            repository_id=review.repository_id,
            github_comment_id=0,
            signal=body.signal,
            feedback_text=None,
            developer_login=current_user.email,
        )
    )
    await db.commit()


@router.get("/reviews/{review_id}/auto-fix", response_model=AutoFixStatusResponse)
async def get_autofix_status(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutoFixStatusResponse:
    result = await db.execute(
        select(AutoFixPR)
        .where(AutoFixPR.review_id == review_id)
        .order_by(AutoFixPR.created_at.desc())
        .limit(1)
    )
    autofix = result.scalar_one_or_none()
    if autofix is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No auto-fix found")
    return AutoFixStatusResponse.model_validate(autofix)
