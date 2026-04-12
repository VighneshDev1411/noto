import re
import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from src.models.autofix import AutoFixPR
from src.models.repository import Repository
from src.models.review import Review, ReviewComment
from src.services.github import GitHubService
from src.services.suggestion import parse_suggestion

logger = structlog.get_logger()

_SUGGESTION_PATTERN = re.compile(r"```suggestion\s*\n(.*?)```", re.DOTALL)


class SuggestionInfo:
    def __init__(self, line_number: int, code: str, comment_id: uuid.UUID) -> None:
        self.line_number = line_number
        self.code = code
        self.comment_id = comment_id


class AutoFixService:
    def __init__(self, github: GitHubService) -> None:
        self._github = github

    def _collect_suggestions(self, comments: list[ReviewComment]) -> dict[str, list[SuggestionInfo]]:
        by_file: dict[str, list[SuggestionInfo]] = {}
        for comment in comments:
            suggestion = parse_suggestion(comment.body)
            if suggestion is None:
                continue
            info = SuggestionInfo(
                line_number=comment.line_number,
                code=suggestion,
                comment_id=comment.id,
            )
            by_file.setdefault(comment.file_path, []).append(info)

        for suggestions in by_file.values():
            suggestions.sort(key=lambda s: s.line_number, reverse=True)

        return by_file

    async def _apply_file_suggestions(
        self,
        owner: str,
        repo: str,
        branch: str,
        file_path: str,
        suggestions: list[SuggestionInfo],
    ) -> str:
        content, file_sha = await self._github.get_file_content_with_sha(owner, repo, file_path, branch)
        lines = content.split("\n")

        for suggestion in suggestions:
            idx = suggestion.line_number - 1
            if 0 <= idx < len(lines):
                lines[idx] = suggestion.code

        new_content = "\n".join(lines)
        commit_sha = await self._github.update_file(
            owner=owner,
            repo=repo,
            path=file_path,
            content=new_content,
            file_sha=file_sha,
            branch=branch,
            message=f"fix: apply AI review suggestions for {file_path}",
        )
        return commit_sha

    async def create_fix_pr(
        self,
        db: AsyncSession,
        autofix: AutoFixPR,
        review: Review,
        repository: Repository,
    ) -> AutoFixPR:
        owner = repository.github_owner
        repo = repository.github_repo
        log = logger.bind(autofix_id=str(autofix.id), review_id=str(review.id))

        autofix.status = "creating"
        await db.commit()

        try:
            pr = await self._github.get_pull_request(owner, repo, review.pr_number)
            head_sha = pr.head_sha
            base_ref = pr.base_ref

            result = await db.execute(
                select(Review)
                .options(selectinload(Review.comments))
                .where(Review.id == review.id)
            )
            review_with_comments = result.scalar_one()

            by_file = self._collect_suggestions(review_with_comments.comments)
            if not by_file:
                autofix.status = "failed"
                autofix.error_message = "No suggestions found in review comments"
                await db.commit()
                return autofix

            autofix.findings_count = sum(len(s) for s in by_file.values())

            branch_name = f"autofix/pr-{review.pr_number}-{str(autofix.id)[:8]}"
            await self._github.create_branch(owner, repo, branch_name, head_sha)
            autofix.fix_branch = branch_name

            commit_shas: list[str] = []
            applied = 0

            for file_path, suggestions in by_file.items():
                try:
                    sha = await self._apply_file_suggestions(owner, repo, branch_name, file_path, suggestions)
                    commit_shas.append(sha)
                    applied += len(suggestions)
                    log.info("file_fixed", file=file_path, suggestions=len(suggestions))
                except Exception:
                    log.warning("file_fix_failed", file=file_path)

            if applied == 0:
                autofix.status = "failed"
                autofix.error_message = "Failed to apply any suggestions"
                await db.commit()
                return autofix

            title = f"fix: AI review fixes for PR #{review.pr_number}"
            body = (
                f"## Auto-Fix PR\n\n"
                f"Automatically applies **{applied}** code suggestions from "
                f"[AI review of PR #{review.pr_number}]"
                f"(https://github.com/{owner}/{repo}/pull/{review.pr_number}).\n\n"
                f"**Files modified:** {len(commit_shas)}\n"
                f"**Suggestions applied:** {applied}/{autofix.findings_count}"
            )

            fix_pr_number, fix_pr_url = await self._github.create_pull_request(
                owner=owner,
                repo=repo,
                title=title,
                body=body,
                head=branch_name,
                base=base_ref,
            )

            autofix.status = "created"
            autofix.fix_pr_number = fix_pr_number
            autofix.fix_pr_url = fix_pr_url
            autofix.applied_count = applied
            autofix.commit_shas = commit_shas  # type: ignore[assignment]
            await db.commit()

            log.info("autofix_pr_created", fix_pr=fix_pr_number, applied=applied)
            return autofix

        except Exception as e:
            autofix.status = "failed"
            autofix.error_message = str(e)[:500]
            await db.commit()
            log.error("autofix_failed", error=str(e))
            return autofix
