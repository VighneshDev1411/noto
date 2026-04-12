import operator
import uuid
from typing import Annotated, TypedDict

from src.schemas.github import PullRequest
from src.schemas.review import ReviewFinding
from src.utils.diff_parser import DiffFile


class SpecialistResult(TypedDict):
    domain: str
    findings: list[ReviewFinding]
    summary: str
    input_tokens: int
    output_tokens: int


class AgentState(TypedDict):
    pr: PullRequest
    diff_files: list[DiffFile]
    repository_id: uuid.UUID | None

    rag_context: str
    rag_pattern_ids: list[str]

    active_domains: list[str]
    planner_reasoning: str

    specialist_results: Annotated[list[SpecialistResult], operator.add]

    final_findings: list[ReviewFinding]
    final_summary: str

    judge_scores: list[dict[str, object]]
    original_finding_count: int
    filtered_finding_count: int

    total_input_tokens: Annotated[int, operator.add]
    total_output_tokens: Annotated[int, operator.add]
    total_cost_usd: Annotated[float, operator.add]
