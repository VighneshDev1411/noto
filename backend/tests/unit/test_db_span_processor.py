import asyncio
import uuid

import pytest

from src.observability.tracing import init_tracing, node_span, record_run, trim_payload


def test_trim_payload_under_limit() -> None:
    assert trim_payload("hello", 100) == "hello"


def test_trim_payload_over_limit() -> None:
    text = "x" * 5000
    out = trim_payload(text, 100)
    assert out.startswith("x" * 100)
    assert "truncated" in out


@pytest.mark.asyncio
async def test_record_run_captures_node_span() -> None:
    init_tracing()
    review_id = uuid.uuid4()

    async with record_run() as spans:
        async with node_span("planner", review_id=review_id) as span:
            span.set_attribute("noto.tokens.input", 42)
            span.set_attribute("noto.tokens.output", 17)
            span.set_attribute("noto.cost_usd", 0.0123)
            span.set_attribute("noto.input.preview", "diff snippet")
            span.set_attribute("noto.output.preview", "domains=[bug]")

    assert len(spans) == 1
    s = spans[0]
    assert s["node_name"] == "planner"
    assert s["input_tokens"] == 42
    assert s["output_tokens"] == 17
    assert abs(s["cost_usd"] - 0.0123) < 1e-9
    assert s["status"] == "ok"
    assert s["review_id"] == str(review_id)
    assert s["input_payload"] == {"preview": "diff snippet"}
    assert s["output_payload"] == {"preview": "domains=[bug]"}
    assert s["otel_span_id"]
    assert s["otel_trace_id"]


@pytest.mark.asyncio
async def test_record_run_isolates_outside_spans() -> None:
    init_tracing()
    async with node_span("planner", review_id=None):
        pass

    async with record_run() as spans:
        pass
    assert spans == []


@pytest.mark.asyncio
async def test_node_span_records_error_status() -> None:
    init_tracing()
    async with record_run() as spans:
        with pytest.raises(RuntimeError):
            async with node_span("judge", review_id=uuid.uuid4()):
                raise RuntimeError("boom")

    assert len(spans) == 1
    assert spans[0]["status"] == "error"
    assert "boom" in (spans[0]["error_message"] or "")


@pytest.mark.asyncio
async def test_record_run_parallel_specialists_all_captured() -> None:
    init_tracing()
    review_id = uuid.uuid4()

    async def run(domain: str) -> None:
        async with node_span(f"{domain}_specialist", review_id=review_id) as span:
            span.set_attribute("noto.tokens.input", 10)
            await asyncio.sleep(0)

    async with record_run() as spans:
        await asyncio.gather(*(run(d) for d in ("security", "bug", "style", "performance")))

    assert {s["node_name"] for s in spans} == {
        "security_specialist", "bug_specialist", "style_specialist", "performance_specialist"
    }
