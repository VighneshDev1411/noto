import re
from dataclasses import dataclass, field
from enum import StrEnum

DIFF_HEADER_PATTERN = re.compile(r"^diff --git a/(.*) b/(.*)$")
HUNK_HEADER_PATTERN = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
BINARY_PATTERN = re.compile(r"^Binary files .* differ$")
RENAME_FROM_PATTERN = re.compile(r"^rename from (.*)$")
RENAME_TO_PATTERN = re.compile(r"^rename to (.*)$")


class LineType(StrEnum):
    ADD = "add"
    DELETE = "delete"
    CONTEXT = "context"


class FileStatus(StrEnum):
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"
    BINARY = "binary"


@dataclass
class DiffLine:
    type: LineType
    content: str
    old_line_number: int | None = None
    new_line_number: int | None = None
    position: int = 0


@dataclass
class Hunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLine] = field(default_factory=list)


@dataclass
class DiffFile:
    path: str
    status: FileStatus
    hunks: list[Hunk] = field(default_factory=list)
    old_path: str | None = None
    is_binary: bool = False

    @property
    def added_lines(self) -> list[DiffLine]:
        return [line for hunk in self.hunks for line in hunk.lines if line.type == LineType.ADD]

    @property
    def deleted_lines(self) -> list[DiffLine]:
        return [line for hunk in self.hunks for line in hunk.lines if line.type == LineType.DELETE]


SKIP_EXTENSIONS = {
    ".lock",
    ".map",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".svg",
    ".webp",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".pyc",
    ".pyo",
    ".class",
    ".o",
    ".so",
    ".dll",
}

SKIP_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
    "composer.lock",
}


def should_skip_file(path: str) -> bool:
    filename = path.rsplit("/", 1)[-1] if "/" in path else path
    if filename in SKIP_FILENAMES:
        return True
    lower = filename.lower()
    if ".min.js" in lower or ".min.css" in lower:
        return True
    ext = "." + filename.rsplit(".", 1)[-1] if "." in filename else ""
    return ext.lower() in SKIP_EXTENSIONS


def parse_diff(diff_text: str) -> list[DiffFile]:
    if not diff_text.strip():
        return []

    files: list[DiffFile] = []
    lines = diff_text.split("\n")
    i = 0

    while i < len(lines):
        header_match = DIFF_HEADER_PATTERN.match(lines[i])
        if not header_match:
            i += 1
            continue

        old_path = header_match.group(1)
        new_path = header_match.group(2)
        i += 1

        status = FileStatus.MODIFIED
        is_binary = False
        rename_from = None

        while i < len(lines) and not lines[i].startswith("diff --git") and not HUNK_HEADER_PATTERN.match(lines[i]):
            line = lines[i]
            if line.startswith("new file"):
                status = FileStatus.ADDED
            elif line.startswith("deleted file"):
                status = FileStatus.DELETED
            elif BINARY_PATTERN.match(line):
                is_binary = True
                status = FileStatus.BINARY
            elif RENAME_FROM_PATTERN.match(line):
                m = RENAME_FROM_PATTERN.match(line)
                if m:
                    rename_from = m.group(1)
                status = FileStatus.RENAMED
            i += 1

        diff_file = DiffFile(
            path=new_path,
            status=status,
            old_path=rename_from or (old_path if old_path != new_path else None),
            is_binary=is_binary,
        )

        position = 0

        while i < len(lines) and not lines[i].startswith("diff --git"):
            hunk_match = HUNK_HEADER_PATTERN.match(lines[i])
            if not hunk_match:
                i += 1
                continue

            old_start = int(hunk_match.group(1))
            old_count = int(hunk_match.group(2) or "1")
            new_start = int(hunk_match.group(3))
            new_count = int(hunk_match.group(4) or "1")

            hunk = Hunk(old_start=old_start, old_count=old_count, new_start=new_start, new_count=new_count)
            position += 1
            i += 1

            old_line = old_start
            new_line = new_start

            while i < len(lines) and not lines[i].startswith("diff --git") and not HUNK_HEADER_PATTERN.match(lines[i]):
                raw = lines[i]
                if not raw:
                    i += 1
                    continue

                prefix = raw[0]
                content = raw[1:] if len(raw) > 1 else ""
                position += 1

                if prefix == "+":
                    hunk.lines.append(
                        DiffLine(
                            type=LineType.ADD,
                            content=content,
                            new_line_number=new_line,
                            position=position,
                        )
                    )
                    new_line += 1
                elif prefix == "-":
                    hunk.lines.append(
                        DiffLine(
                            type=LineType.DELETE,
                            content=content,
                            old_line_number=old_line,
                            position=position,
                        )
                    )
                    old_line += 1
                elif prefix == " ":
                    hunk.lines.append(
                        DiffLine(
                            type=LineType.CONTEXT,
                            content=content,
                            old_line_number=old_line,
                            new_line_number=new_line,
                            position=position,
                        )
                    )
                    old_line += 1
                    new_line += 1
                elif prefix == "\\":
                    pass

                i += 1

            diff_file.hunks.append(hunk)

        files.append(diff_file)

    return files


def find_position_for_line(diff_file: DiffFile, target_line: int, side: str = "RIGHT") -> int | None:
    for hunk in diff_file.hunks:
        for line in hunk.lines:
            if side == "RIGHT" and line.new_line_number == target_line:
                return line.position
            if side == "LEFT" and line.old_line_number == target_line:
                return line.position
    return None
