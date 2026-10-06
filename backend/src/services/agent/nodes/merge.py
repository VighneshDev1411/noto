from src.schemas.review import ReviewFinding
from src.services.agent.state import AgentState, SpecialistResult

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "suggestion": 4}


def sort_by_severity(findings: list[ReviewFinding]) -> list[ReviewFinding]:
    return sorted(findings, key=lambda f: SEVERITY_ORDER.get(f.severity, 99))


def deduplicate(results: list[SpecialistResult]) -> list[ReviewFinding]:
    seen: dict[tuple[str, int], ReviewFinding] = {}
    for result in results:
        for finding in result["findings"]:
            key = (finding.file_path, finding.line_number)
            existing = seen.get(key)
            if existing is None or SEVERITY_ORDER.get(finding.severity, 99) < SEVERITY_ORDER.get(existing.severity, 99):
                seen[key] = finding
    return sort_by_severity(list(seen.values()))


async def merge_node(state: AgentState) -> dict[str, object]:
    return {"final_findings": deduplicate(state["specialist_results"])}
