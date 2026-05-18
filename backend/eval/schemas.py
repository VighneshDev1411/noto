from __future__ import annotations

import uuid
from datetime import datetime  # noqa: TC003
from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.review import ReviewFinding  # noqa: TC001

Severity = Literal["critical", "high", "medium", "low", "suggestion"]
Category = Literal["security", "bug", "style", "performance"]
MatchType = Literal["true_positive", "false_positive", "false_negative"]
FixtureSource = Literal["synthetic", "oss"]


class ExpectedFinding(BaseModel):
    file_path: str
    line_number: int
    severity: Severity
    category: Category
    rationale: str = ""
    line_tolerance: int = 2


class Fixture(BaseModel):
    id: str
    source: FixtureSource
    repo: str | None = None
    pr_number: int | None = None
    pr_title: str
    pr_body: str = ""
    diff: str
    expected_findings: list[ExpectedFinding] = Field(default_factory=list)
    expected_summary_keywords: list[str] = Field(default_factory=list)


class FindingMatch(BaseModel):
    match_type: MatchType
    expected: ExpectedFinding | None = None
    actual: ReviewFinding | None = None
    line_delta: int | None = None
    category_match: bool = False
    severity_match: bool = False


class CaseResult(BaseModel):
    fixture_id: str
    matches: list[FindingMatch]
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1: float
    cost_usd: float
    duration_ms: int
    input_tokens: int
    output_tokens: int
    summary: str = ""
    error: str | None = None


class RunSummary(BaseModel):
    run_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    suite_name: str
    git_sha: str | None = None
    model_specialist: str
    model_planner: str
    model_judge: str | None = None
    settings_snapshot: dict[str, str | int | float | bool] = Field(default_factory=dict)
    started_at: datetime
    completed_at: datetime
    total_cases: int
    completed_cases: int
    failed_cases: int
    avg_precision: float
    avg_recall: float
    avg_f1: float
    false_positive_rate: float
    total_cost_usd: float
    avg_cost_usd: float
    p50_latency_ms: int
    p95_latency_ms: int
    cases: list[CaseResult] = Field(default_factory=list)
