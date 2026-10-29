import base64
import re

import structlog

from src.services.github import GitHubService

logger = structlog.get_logger()

_SUGGESTION_PATTERN = re.compile(r"```suggestion\s*\n(.*?)```", re.DOTALL)


def parse_suggestion(body: str) -> str | None:
    match = _SUGGESTION_PATTERN.search(body)
    if match is None:
        return None
    return match.group(1).rstrip("\n")


async def apply_suggestion(
    github: GitHubService,
    owner: str,
    repo: str,
    branch: str,
    file_path: str,
    line_number: int,
    suggestion_code: str,
) -> str:
    client = await github._get_client()
    await github._rate_limiter.wait_if_needed()

    response = await client.get(
        f"/repos/{owner}/{repo}/contents/{file_path}",
        params={"ref": branch},
    )
    github._rate_limiter.update_from_headers(dict(response.headers))

    if response.status_code >= 400:
        from src.services.github import GitHubAPIError

        raise GitHubAPIError(response.status_code, response.text)

    data = response.json()
    file_sha = data["sha"]
    content = base64.b64decode(data["content"]).decode("utf-8")

    lines = content.split("\n")
    if 1 <= line_number <= len(lines):
        lines[line_number - 1] = suggestion_code
    else:
        lines.append(suggestion_code)

    new_content = "\n".join(lines)
    encoded = base64.b64encode(new_content.encode("utf-8")).decode("utf-8")

    message = f"Apply AI suggestion for {file_path}:{line_number}"

    update_response = await client.put(
        f"/repos/{owner}/{repo}/contents/{file_path}",
        json={
            "message": message,
            "content": encoded,
            "sha": file_sha,
            "branch": branch,
        },
    )
    github._rate_limiter.update_from_headers(dict(update_response.headers))

    if update_response.status_code >= 400:
        from src.services.github import GitHubAPIError

        raise GitHubAPIError(update_response.status_code, update_response.text)

    commit_sha: str = update_response.json()["commit"]["sha"]
    logger.info("suggestion_applied", file_path=file_path, line=line_number, commit=commit_sha)
    return commit_sha
