from pydantic import BaseModel


class PullRequest(BaseModel):
    number: int
    title: str
    body: str | None = None
    state: str
    head_sha: str
    head_ref: str
    base_sha: str
    base_ref: str
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0
    user_login: str = ""


class PullRequestFile(BaseModel):
    filename: str
    status: str
    additions: int = 0
    deletions: int = 0
    changes: int = 0
    patch: str | None = None
    previous_filename: str | None = None


class ReviewCommentRequest(BaseModel):
    path: str
    position: int | None = None
    line: int | None = None
    side: str = "RIGHT"
    body: str


class CreateReviewRequest(BaseModel):
    body: str
    event: str = "COMMENT"
    comments: list[ReviewCommentRequest] = []
