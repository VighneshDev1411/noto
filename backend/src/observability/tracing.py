from __future__ import annotations

import contextlib
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import structlog
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor, TracerProvider

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger()

_PAYLOAD_TRIM = 4000
_initialized = False

_active_recorder: ContextVar[list[dict[str, Any]] | None] = ContextVar("noto_span_recorder", default=None)


def _number(value: object) -> float:
    return float(value) if isinstance(value, int | float) else 0.0


class DBSpanProcessor(SpanProcessor):
    def on_start(self, span: Any, parent_context: Any = None) -> None:
        return

    def on_end(self, span: ReadableSpan) -> None:
        recorder = _active_recorder.get()
        if recorder is None:
            return
        attrs = dict(span.attributes or {})
        if not attrs.get("noto.node"):
            return
        start_ns = span.start_time or 0
        end_ns = span.end_time or start_ns
        duration_ms = max(0, int((end_ns - start_ns) / 1_000_000))
        ctx = span.get_span_context()
        if ctx is None:
            return
        status_code = span.status.status_code
        status_value = "error" if status_code.name == "ERROR" else "ok"
        error_message = span.status.description if status_value == "error" else None
        parent = span.parent
        parent_span_id = format(parent.span_id, "016x") if parent else None
        recorder.append(
            {
                "review_id": attrs.get("noto.review_id"),
                "parent_span_id": parent_span_id,
                "otel_span_id": format(ctx.span_id, "016x"),
                "otel_trace_id": format(ctx.trace_id, "032x"),
                "node_name": str(attrs.get("noto.node")),
                "started_at": datetime.fromtimestamp(start_ns / 1_000_000_000, tz=UTC),
                "duration_ms": duration_ms,
                "input_tokens": int(_number(attrs.get("noto.tokens.input"))),
                "output_tokens": int(_number(attrs.get("noto.tokens.output"))),
                "cost_usd": _number(attrs.get("noto.cost_usd")),
                "input_payload": {"preview": attrs["noto.input.preview"]} if "noto.input.preview" in attrs else None,
                "output_payload": {"preview": attrs["noto.output.preview"]} if "noto.output.preview" in attrs else None,
                "status": status_value,
                "error_message": error_message,
                "attributes": {
                    k: v
                    for k, v in attrs.items()
                    if k.startswith("noto.")
                    and k
                    not in {
                        "noto.review_id",
                        "noto.node",
                        "noto.tokens.input",
                        "noto.tokens.output",
                        "noto.cost_usd",
                        "noto.input.preview",
                        "noto.output.preview",
                    }
                },
            }
        )

    def shutdown(self) -> None:
        return

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


def init_tracing() -> None:
    global _initialized
    if _initialized:
        return
    current = trace.get_tracer_provider()
    if isinstance(current, TracerProvider):
        current.add_span_processor(DBSpanProcessor())
    else:
        provider = TracerProvider(resource=Resource.create({"service.name": "noto-agent"}))
        provider.add_span_processor(DBSpanProcessor())
        trace.set_tracer_provider(provider)
    _initialized = True


def _tracer() -> trace.Tracer:
    return trace.get_tracer("noto.agent")


def trim_payload(text: str, limit: int = _PAYLOAD_TRIM) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n…[truncated {len(text) - limit} chars]"


@asynccontextmanager
async def node_span(node_name: str, *, review_id: uuid.UUID | None) -> AsyncIterator[trace.Span]:
    with _tracer().start_as_current_span(f"node.{node_name}") as span:
        span.set_attribute("noto.node", node_name)
        if review_id is not None:
            span.set_attribute("noto.review_id", str(review_id))
        try:
            yield span
        except Exception as exc:
            span.set_status(trace.Status(trace.StatusCode.ERROR, str(exc)))
            span.set_attribute("noto.error", str(exc)[:500])
            raise


@asynccontextmanager
async def record_run() -> AsyncIterator[list[dict[str, Any]]]:
    spans: list[dict[str, Any]] = []
    token = _active_recorder.set(spans)
    try:
        yield spans
    finally:
        _active_recorder.reset(token)


async def flush_spans(
    db: AsyncSession,
    review_id: uuid.UUID,
    spans: list[dict[str, Any]],
) -> None:
    if not spans:
        return
    from src.models.agent_span import AgentSpan

    try:
        for record in spans:
            record_review_id = record.get("review_id")
            resolved_id: uuid.UUID
            if record_review_id:
                try:
                    resolved_id = uuid.UUID(str(record_review_id))
                except ValueError:
                    resolved_id = review_id
            else:
                resolved_id = review_id
            db.add(
                AgentSpan(
                    review_id=resolved_id,
                    parent_span_id=record["parent_span_id"],
                    otel_span_id=record["otel_span_id"],
                    otel_trace_id=record["otel_trace_id"],
                    node_name=record["node_name"],
                    started_at=record["started_at"],
                    duration_ms=record["duration_ms"],
                    input_tokens=record["input_tokens"],
                    output_tokens=record["output_tokens"],
                    cost_usd=record["cost_usd"],
                    input_payload=record["input_payload"],
                    output_payload=record["output_payload"],
                    status=record["status"],
                    error_message=record["error_message"],
                    attributes=record["attributes"] or None,
                )
            )
        await db.flush()
    except Exception:
        logger.warning("agent_spans_flush_failed", count=len(spans))
        with contextlib.suppress(Exception):
            await db.rollback()
