import re

import httpx
import structlog

from src.config import settings
from src.schemas.github import CreateReviewRequest, PullRequest, PullRequestFile
from src.utils.rate_limiter import GitHubRateLimiter

logger = structlog.get_logger()

GITHUB_API_BASE = "https://api.github.com"
LINK_NEXT_PATTERN = re.compile(r'<([^>]+)>;\s*rel="next"')


class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"GitHub API error {status_code}: {message}")


class GitHubService:
    def __init__(self, token: str | None = None) -> None:
        self._token = token or settings.GITHUB_TOKEN
        self._rate_limiter = GitHubRateLimiter()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=GITHUB_API_BASE,
                headers={
                    "Authorization": f"token {self._token}",
                    "Accept": "application/vnd.github.v3+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                },
                timeout=30.0,
            )
        return self._client

    async def _request(self, method: str, url: str, **kwargs) -> httpx.Response:  # type: ignore[no-untyped-def]
        await self._rate_limiter.wait_if_needed()

        client = await self._get_client()
        response = await client.request(method, url, **kwargs)
        self._rate_limiter.update_from_headers(dict(response.headers))

        if response.status_code >= 400:
            raise GitHubAPIError(response.status_code, response.text)

        return response

    async def _paginate(self, url: str) -> list[dict]:  # type: ignore[type-arg]
        results: list[dict] = []  # type: ignore[type-arg]
        current_url = url

        while current_url:
            response = await self._request("GET", current_url)
            data = response.json()
            if isinstance(data, list):
                results.extend(data)
            else:
                results.append(data)

            link_header = response.headers.get("link", "")
            match = LINK_NEXT_PATTERN.search(link_header)
            current_url = match.group(1) if match else ""

        return results

    async def get_pull_request(self, owner: str, repo: str, pr_number: int) -> PullRequest:
        response = await self._request("GET", f"/repos/{owner}/{repo}/pulls/{pr_number}")
        data = response.json()

        return PullRequest(
            number=data["number"],
            title=data["title"],
            body=data.get("body"),
            state=data["state"],
            head_sha=data["head"]["sha"],
            head_ref=data["head"]["ref"],
            base_sha=data["base"]["sha"],
            base_ref=data["base"]["ref"],
            additions=data.get("additions", 0),
            deletions=data.get("deletions", 0),
            changed_files=data.get("changed_files", 0),
            user_login=data["user"]["login"],
        )

    async def get_pull_request_diff(self, owner: str, repo: str, pr_number: int) -> str:
        client = await self._get_client()
        await self._rate_limiter.wait_if_needed()

        response = await client.get(
            f"/repos/{owner}/{repo}/pulls/{pr_number}",
            headers={"Accept": "application/vnd.github.v3.diff"},
        )
        self._rate_limiter.update_from_headers(dict(response.headers))

        if response.status_code >= 400:
            raise GitHubAPIError(response.status_code, response.text)

        return response.text

    async def get_pull_request_files(self, owner: str, repo: str, pr_number: int) -> list[PullRequestFile]:
        data = await self._paginate(f"/repos/{owner}/{repo}/pulls/{pr_number}/files")
        return [
            PullRequestFile(
                filename=f["filename"],
                status=f["status"],
                additions=f.get("additions", 0),
                deletions=f.get("deletions", 0),
                changes=f.get("changes", 0),
                patch=f.get("patch"),
                previous_filename=f.get("previous_filename"),
            )
            for f in data
        ]

    async def get_file_content(self, owner: str, repo: str, path: str, ref: str) -> str:
        client = await self._get_client()
        await self._rate_limiter.wait_if_needed()

        response = await client.get(
            f"/repos/{owner}/{repo}/contents/{path}",
            params={"ref": ref},
            headers={"Accept": "application/vnd.github.v3.raw"},
        )
        self._rate_limiter.update_from_headers(dict(response.headers))

        if response.status_code >= 400:
            raise GitHubAPIError(response.status_code, response.text)

        return response.text

    async def create_review(self, owner: str, repo: str, pr_number: int, review: CreateReviewRequest, commit_sha: str) -> int:
        payload: dict = {  # type: ignore[type-arg]
            "body": review.body,
            "event": review.event,
            "commit_id": commit_sha,
        }

        if review.comments:
            payload["comments"] = [
                {
                    "path": c.path,
                    "body": c.body,
                    **({"line": c.line, "side": c.side} if c.line else {"position": c.position}),
                }
                for c in review.comments
            ]

        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
            json=payload,
        )
        data = response.json()
        review_id: int = data["id"]

        logger.info("github_review_posted", review_id=review_id, pr=pr_number, comments=len(review.comments))
        return review_id

    async def get_commits(self, owner: str, repo: str, pr_number: int) -> list[str]:
        data = await self._paginate(f"/repos/{owner}/{repo}/pulls/{pr_number}/commits")
        return [c["commit"]["message"].split("\n")[0] for c in data if isinstance(c, dict) and "commit" in c]

    async def get_compare_diff(self, owner: str, repo: str, base: str, head: str) -> str:
        client = await self._get_client()
        await self._rate_limiter.wait_if_needed()

        response = await client.get(
            f"/repos/{owner}/{repo}/compare/{base}...{head}",
            headers={"Accept": "application/vnd.github.v3.diff"},
        )
        self._rate_limiter.update_from_headers(dict(response.headers))

        if response.status_code >= 400:
            raise GitHubAPIError(response.status_code, response.text)

        return response.text

    async def post_issue_comment(self, owner: str, repo: str, pr_number: int, body: str) -> int:
        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{pr_number}/comments",
            json={"body": body},
        )
        data = response.json()
        comment_id: int = data["id"]
        logger.info("issue_comment_posted", comment_id=comment_id, pr=pr_number)
        return comment_id

    async def create_webhook(self, owner: str, repo: str, webhook_url: str, secret: str) -> int:
        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/hooks",
            json={
                "name": "web",
                "active": True,
                "events": ["pull_request", "pull_request_review_comment"],
                "config": {
                    "url": webhook_url,
                    "content_type": "json",
                    "secret": secret,
                    "insecure_ssl": "0",
                },
            },
        )
        data = response.json()
        hook_id: int = data["id"]
        logger.info("webhook_created", owner=owner, repo=repo, hook_id=hook_id)
        return hook_id

    async def delete_webhook(self, owner: str, repo: str, hook_id: int) -> None:
        try:
            await self._request("DELETE", f"/repos/{owner}/{repo}/hooks/{hook_id}")
            logger.info("webhook_deleted", owner=owner, repo=repo, hook_id=hook_id)
        except GitHubAPIError as e:
            if e.status_code != 404:
                raise

    async def create_branch(self, owner: str, repo: str, branch_name: str, sha: str) -> None:
        await self._request(
            "POST",
            f"/repos/{owner}/{repo}/git/refs",
            json={"ref": f"refs/heads/{branch_name}", "sha": sha},
        )
        logger.info("branch_created", owner=owner, repo=repo, branch=branch_name)

    async def get_file_content_with_sha(self, owner: str, repo: str, path: str, ref: str) -> tuple[str, str]:
        response = await self._request(
            "GET",
            f"/repos/{owner}/{repo}/contents/{path}",
            params={"ref": ref},
        )
        data = response.json()
        import base64
        content = base64.b64decode(data["content"]).decode("utf-8")
        return content, data["sha"]

    async def update_file(
        self, owner: str, repo: str, path: str, content: str, file_sha: str, branch: str, message: str
    ) -> str:
        import base64
        encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
        response = await self._request(
            "PUT",
            f"/repos/{owner}/{repo}/contents/{path}",
            json={
                "message": message,
                "content": encoded,
                "sha": file_sha,
                "branch": branch,
            },
        )
        data = response.json()
        commit_sha: str = data["commit"]["sha"]
        logger.info("file_updated", path=path, commit=commit_sha[:8])
        return commit_sha

    async def create_pull_request(
        self, owner: str, repo: str, title: str, body: str, head: str, base: str
    ) -> tuple[int, str]:
        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls",
            json={"title": title, "body": body, "head": head, "base": base},
        )
        data = response.json()
        pr_number: int = data["number"]
        html_url: str = data["html_url"]
        logger.info("pull_request_created", pr=pr_number, url=html_url)
        return pr_number, html_url

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
