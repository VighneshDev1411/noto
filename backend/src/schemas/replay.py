from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel

if TYPE_CHECKING:
    import uuid


class FindingChange(BaseModel):
    status: Literal["kept", "added", "dropped"]
    file_path: str
    line_number: int
    severity: str
    category: str
    body: str


class ReplayResponse(BaseModel):
    replay_review_id: uuid.UUID
    original_finding_count: int
    new_finding_count: int
    kept: int
    added: int
    dropped: int
    cost_usd: float
    duration_ms: int
    changes: list[FindingChange]
