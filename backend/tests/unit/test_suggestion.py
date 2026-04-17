from src.services.suggestion import parse_suggestion


class TestParseSuggestion:
    def test_extracts_suggestion_code(self) -> None:
        body = "Issue found:\n```suggestion\nfixed_code()\n```\nPlease fix."
        assert parse_suggestion(body) == "fixed_code()"

    def test_returns_none_without_suggestion_block(self) -> None:
        assert parse_suggestion("Just a regular comment") is None

    def test_returns_none_for_regular_code_block(self) -> None:
        assert parse_suggestion("```python\ncode()\n```") is None

    def test_handles_multiline_suggestion(self) -> None:
        body = "```suggestion\nline1()\nline2()\nline3()\n```"
        result = parse_suggestion(body)
        assert "line1()" in result
        assert "line3()" in result

    def test_strips_trailing_newline(self) -> None:
        body = "```suggestion\ncode()\n\n```"
        result = parse_suggestion(body)
        assert not result.endswith("\n")

    def test_empty_body(self) -> None:
        assert parse_suggestion("") is None
