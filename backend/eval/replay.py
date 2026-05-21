from __future__ import annotations

import argparse
import asyncio
import sys
import time
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.schemas.replay import ReplayResponse


_SEV_COLORS = {
    "critical": "\033[91m",
    "high": "\033[93m",
    "medium": "\033[94m",
    "low": "\033[37m",
    "suggestion": "\033[90m",
}
_RESET = "\033[0m"
_GREEN = "\033[92m"
_RED = "\033[91m"
_GRAY = "\033[90m"


def _sev(s: str) -> str:
    return f"{_SEV_COLORS.get(s, '')}{s.upper()}{_RESET}"


def _print_report(resp: ReplayResponse) -> None:
    print("=" * 60)
    print(f"Replay of review  {resp.replay_review_id}")
    print("=" * 60)
    print(f"  {_GREEN}Kept:   {resp.kept:3d}{_RESET}  (same findings, prompts unchanged)")
    print(f"  {_GREEN}Added:  {resp.added:3d}{_RESET}  (new findings with current prompts)")
    print(f"  {_RED}Dropped:{resp.dropped:3d}{_RESET}  (old findings no longer flagged)")
    print(f"  Cost: ${resp.cost_usd:.4f}   Duration: {resp.duration_ms}ms")

    added = [c for c in resp.changes if c.status == "added"]
    dropped = [c for c in resp.changes if c.status == "dropped"]

    if added:
        print(f"\n{_GREEN}ADDED{_RESET}")
        for c in added:
            print(f"  [{_sev(c.severity)}] {c.file_path}:{c.line_number}  ({c.category})")
            body_preview = c.body[:120].replace("\n", " ")
            print(f"    {body_preview}")

    if dropped:
        print(f"\n{_RED}DROPPED{_RESET}")
        for c in dropped:
            print(f"  [{_sev(c.severity)}] {c.file_path}:{c.line_number}  ({c.category})")
            body_preview = c.body[:120].replace("\n", " ")
            print(f"    {_GRAY}{body_preview}{_RESET}")

    print()


async def _run(review_id: uuid.UUID) -> int:
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from src.database import async_session_factory
    from src.models.review import Review, ReviewComment
    from src.schemas.github import PullRequest
    from src.schemas.replay import FindingChange, ReplayResponse
    from src.services.agent.service import AgentService
    from src.services.rag import RAGService
    from src.utils.diff_parser import parse_diff

    async with async_session_factory() as db:
        result = await db.execute(
            select(Review).options(selectinload(Review.comments)).where(Review.id == review_id)
        )
        original = result.scalar_one_or_none()
        if original is None:
            print(f"Review {review_id} not found.", file=sys.stderr)
            return 1

        snapshot = original.input_snapshot
        if not snapshot or "raw_diff" not in snapshot:
            print("Replay not available — this review has no input snapshot.", file=sys.stderr)
            return 1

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

        print(f"Running replay for review {review_id}…")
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
            db.add(ReviewComment(
                review_id=replay_review.id,
                file_path=finding.file_path,
                line_number=finding.line_number,
                side=finding.side,
                body=finding.body,
                severity=finding.severity,
                category=finding.category,
                confidence_score=finding.confidence_score,
            ))
        await db.commit()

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

        resp = ReplayResponse(
            replay_review_id=replay_review.id,
            original_finding_count=len(old_findings),
            new_finding_count=len(new_findings),
            kept=sum(1 for c in changes if c.status == "kept"),
            added=sum(1 for c in changes if c.status == "added"),
            dropped=sum(1 for c in changes if c.status == "dropped"),
            cost_usd=agent_result.cost_usd,
            duration_ms=duration_ms,
            changes=changes,
        )

    _print_report(resp)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m eval.replay", description="Replay a review with current prompts")
    parser.add_argument("--review-id", required=True, help="UUID of the review to replay")
    args = parser.parse_args()

    try:
        review_id = uuid.UUID(args.review_id)
    except ValueError:
        print(f"Invalid UUID: {args.review_id}", file=sys.stderr)
        sys.exit(1)

    sys.exit(asyncio.run(_run(review_id)))


if __name__ == "__main__":
    main()
