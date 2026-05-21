from dataclasses import dataclass

from src.schemas.replay import FindingChange

_line_tol = 2


@dataclass
class _F:
    file_path: str
    line_number: int
    category: str
    severity: str
    body: str


def _compare(old: list[_F], new_findings: list[dict]) -> list[FindingChange]:
    matched_old: set[int] = set()
    matched_new: set[int] = set()
    changes: list[FindingChange] = []

    for oi, o in enumerate(old):
        for ni, n in enumerate(new_findings):
            if ni in matched_new:
                continue
            if o.file_path != n["file_path"]:
                continue
            if o.category.lower() != n["category"].lower():
                continue
            if abs(o.line_number - n["line_number"]) > _line_tol:
                continue
            matched_old.add(oi)
            matched_new.add(ni)
            changes.append(
                FindingChange(
                    status="kept",
                    file_path=o.file_path,
                    line_number=o.line_number,
                    severity=o.severity,
                    category=o.category,
                    body=o.body,
                )
            )
            break

    for oi, o in enumerate(old):
        if oi not in matched_old:
            changes.append(
                FindingChange(
                    status="dropped",
                    file_path=o.file_path,
                    line_number=o.line_number,
                    severity=o.severity,
                    category=o.category,
                    body=o.body,
                )
            )

    for ni, n in enumerate(new_findings):
        if ni not in matched_new:
            changes.append(
                FindingChange(
                    status="added",
                    file_path=n["file_path"],
                    line_number=n["line_number"],
                    severity=n["severity"],
                    category=n["category"],
                    body=n["body"],
                )
            )

    return changes


def _comment(file: str, line: int, cat: str, sev: str = "high") -> _F:
    return _F(file_path=file, line_number=line, category=cat, severity=sev, body=f"{cat} issue at {file}:{line}")


def test_all_kept() -> None:
    old = [_comment("a.py", 10, "bug")]
    new = [{"file_path": "a.py", "line_number": 10, "category": "bug", "severity": "high", "body": "b"}]
    changes = _compare(old, new)
    assert len(changes) == 1
    assert changes[0].status == "kept"


def test_line_tolerance_kept() -> None:
    old = [_comment("a.py", 10, "bug")]
    new = [{"file_path": "a.py", "line_number": 12, "category": "bug", "severity": "high", "body": "b"}]
    changes = _compare(old, new)
    assert changes[0].status == "kept"


def test_line_beyond_tolerance_dropped_and_added() -> None:
    old = [_comment("a.py", 10, "bug")]
    new = [{"file_path": "a.py", "line_number": 20, "category": "bug", "severity": "high", "body": "b"}]
    changes = _compare(old, new)
    statuses = {c.status for c in changes}
    assert "dropped" in statuses
    assert "added" in statuses


def test_category_mismatch_dropped_and_added() -> None:
    old = [_comment("a.py", 10, "bug")]
    new = [{"file_path": "a.py", "line_number": 10, "category": "security", "severity": "high", "body": "b"}]
    changes = _compare(old, new)
    statuses = {c.status for c in changes}
    assert "dropped" in statuses
    assert "added" in statuses


def test_purely_new_finding() -> None:
    old: list[_F] = []
    new = [{"file_path": "b.py", "line_number": 5, "category": "security", "severity": "critical", "body": "x"}]
    changes = _compare(old, new)
    assert len(changes) == 1
    assert changes[0].status == "added"


def test_mixed() -> None:
    old = [
        _comment("a.py", 10, "bug"),
        _comment("b.py", 20, "security"),
    ]
    new = [
        {"file_path": "a.py", "line_number": 10, "category": "bug", "severity": "high", "body": "b"},
        {"file_path": "c.py", "line_number": 5, "category": "style", "severity": "low", "body": "s"},
    ]
    changes = _compare(old, new)
    kept = [c for c in changes if c.status == "kept"]
    dropped = [c for c in changes if c.status == "dropped"]
    added = [c for c in changes if c.status == "added"]
    assert len(kept) == 1
    assert len(dropped) == 1
    assert len(added) == 1
    assert dropped[0].file_path == "b.py"
    assert added[0].file_path == "c.py"
