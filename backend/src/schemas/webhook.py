from pydantic import BaseModel


class PullRequestHead(BaseModel):
    sha: str
    ref: str


class PullRequestBase(BaseModel):
    number: int
    title: str
    head: PullRequestHead
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0


class WebhookRepository(BaseModel):
    full_name: str
    name: str
    owner: dict[str, object]


class PullRequestWebhookPayload(BaseModel):
    action: str
    number: int
    pull_request: PullRequestBase
    repository: WebhookRepository

    @property
    def github_owner(self) -> str:
        return self.repository.full_name.split("/")[0]

    @property
    def github_repo(self) -> str:
        return self.repository.full_name.split("/")[1]
