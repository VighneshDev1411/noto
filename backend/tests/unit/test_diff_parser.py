from src.utils.diff_parser import (
    FileStatus,
    find_position_for_line,
    parse_diff,
    should_skip_file,
)

SIMPLE_DIFF = """diff --git a/src/main.py b/src/main.py
index abc1234..def5678 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,4 +1,5 @@
 import os
+import sys

 def main():
-    print("hello")
+    print("hello world")
"""

MULTI_FILE_DIFF = """diff --git a/file1.py b/file1.py
index abc..def 100644
--- a/file1.py
+++ b/file1.py
@@ -1,3 +1,4 @@
 line1
+new_line
 line2
 line3
diff --git a/file2.py b/file2.py
index abc..def 100644
--- a/file2.py
+++ b/file2.py
@@ -1,3 +1,2 @@
 line1
-removed
 line3
"""

NEW_FILE_DIFF = """diff --git a/new_file.py b/new_file.py
new file mode 100644
index 0000000..abc1234
--- /dev/null
+++ b/new_file.py
@@ -0,0 +1,3 @@
+line1
+line2
+line3
"""

DELETED_FILE_DIFF = """diff --git a/old_file.py b/old_file.py
deleted file mode 100644
index abc1234..0000000
--- a/old_file.py
+++ /dev/null
@@ -1,3 +0,0 @@
-line1
-line2
-line3
"""

BINARY_DIFF = """diff --git a/image.png b/image.png
new file mode 100644
index 0000000..abc1234
Binary files /dev/null and b/image.png differ
"""

RENAME_DIFF = """diff --git a/old_name.py b/new_name.py
similarity index 90%
rename from old_name.py
rename to new_name.py
index abc..def 100644
--- a/old_name.py
+++ b/new_name.py
@@ -1,3 +1,3 @@
 line1
-old_line
+new_line
 line3
"""

MULTI_HUNK_DIFF = """diff --git a/big_file.py b/big_file.py
index abc..def 100644
--- a/big_file.py
+++ b/big_file.py
@@ -1,3 +1,4 @@
 line1
+added_near_top
 line2
 line3
@@ -50,3 +51,4 @@
 line50
+added_near_bottom
 line51
 line52
"""


class TestParseDiff:
    def test_simple_diff(self) -> None:
        files = parse_diff(SIMPLE_DIFF)
        assert len(files) == 1

        f = files[0]
        assert f.path == "src/main.py"
        assert f.status == FileStatus.MODIFIED
        assert len(f.hunks) == 1

        hunk = f.hunks[0]
        assert hunk.old_start == 1
        assert hunk.old_count == 4
        assert hunk.new_start == 1
        assert hunk.new_count == 5

        added = f.added_lines
        assert len(added) == 2
        assert added[0].content == "import sys"
        assert added[0].new_line_number == 2
        assert added[1].content == '    print("hello world")'

        deleted = f.deleted_lines
        assert len(deleted) == 1
        assert deleted[0].content == '    print("hello")'

    def test_multi_file_diff(self) -> None:
        files = parse_diff(MULTI_FILE_DIFF)
        assert len(files) == 2
        assert files[0].path == "file1.py"
        assert files[1].path == "file2.py"

        assert len(files[0].added_lines) == 1
        assert len(files[1].deleted_lines) == 1

    def test_new_file(self) -> None:
        files = parse_diff(NEW_FILE_DIFF)
        assert len(files) == 1
        assert files[0].status == FileStatus.ADDED
        assert len(files[0].added_lines) == 3

    def test_deleted_file(self) -> None:
        files = parse_diff(DELETED_FILE_DIFF)
        assert len(files) == 1
        assert files[0].status == FileStatus.DELETED
        assert len(files[0].deleted_lines) == 3

    def test_binary_file(self) -> None:
        files = parse_diff(BINARY_DIFF)
        assert len(files) == 1
        assert files[0].is_binary is True
        assert files[0].status == FileStatus.BINARY
        assert len(files[0].hunks) == 0

    def test_rename(self) -> None:
        files = parse_diff(RENAME_DIFF)
        assert len(files) == 1
        assert files[0].path == "new_name.py"
        assert files[0].old_path == "old_name.py"
        assert files[0].status == FileStatus.RENAMED

    def test_multi_hunk(self) -> None:
        files = parse_diff(MULTI_HUNK_DIFF)
        assert len(files) == 1
        assert len(files[0].hunks) == 2

        h1 = files[0].hunks[0]
        assert h1.old_start == 1
        assert h1.new_start == 1

        h2 = files[0].hunks[1]
        assert h2.old_start == 50
        assert h2.new_start == 51

    def test_empty_diff(self) -> None:
        files = parse_diff("")
        assert files == []

    def test_whitespace_only_diff(self) -> None:
        files = parse_diff("   \n\n   ")
        assert files == []


class TestPositionMapping:
    def test_find_position_for_added_line(self) -> None:
        files = parse_diff(SIMPLE_DIFF)
        pos = find_position_for_line(files[0], 2, "RIGHT")
        assert pos is not None
        assert pos > 0

    def test_find_position_for_deleted_line(self) -> None:
        files = parse_diff(SIMPLE_DIFF)
        deleted = files[0].deleted_lines
        assert len(deleted) == 1
        old_line = deleted[0].old_line_number
        assert old_line is not None
        pos = find_position_for_line(files[0], old_line, "LEFT")
        assert pos is not None

    def test_position_not_found(self) -> None:
        files = parse_diff(SIMPLE_DIFF)
        pos = find_position_for_line(files[0], 999, "RIGHT")
        assert pos is None

    def test_positions_are_sequential(self) -> None:
        files = parse_diff(SIMPLE_DIFF)
        positions = []
        for hunk in files[0].hunks:
            for line in hunk.lines:
                positions.append(line.position)
        for i in range(1, len(positions)):
            assert positions[i] > positions[i - 1]


class TestShouldSkipFile:
    def test_skip_lock_files(self) -> None:
        assert should_skip_file("package-lock.json") is True
        assert should_skip_file("yarn.lock") is True
        assert should_skip_file("poetry.lock") is True

    def test_skip_binary_extensions(self) -> None:
        assert should_skip_file("image.png") is True
        assert should_skip_file("font.woff2") is True
        assert should_skip_file("archive.zip") is True

    def test_skip_minified(self) -> None:
        assert should_skip_file("bundle.min.js") is True
        assert should_skip_file("styles.min.css") is True

    def test_dont_skip_source(self) -> None:
        assert should_skip_file("main.py") is False
        assert should_skip_file("app.tsx") is False
        assert should_skip_file("README.md") is False

    def test_nested_paths(self) -> None:
        assert should_skip_file("src/assets/logo.png") is True
        assert should_skip_file("src/main.py") is False
