import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from typing import TypedDict

from src.models.agent_span import AgentSpan


class SeedComment(TypedDict):
    file_path: str
    line_number: int
    severity: str
    category: str
    body: str
    confidence_score: int


class SeedReview(TypedDict):
    repo_idx: int
    pr_number: int
    days_ago: int
    summary: str
    status: str
    cost_usd: float
    input_tokens: int
    output_tokens: int
    duration_ms: int
    original_finding_count: int
    filtered_finding_count: int
    comments: list[SeedComment]


CodeSnippet = tuple[tuple[str, str], str, str, str]

CODE: dict[tuple[str, int], CodeSnippet] = {
    ("src/api/payments.py", 23): (
        ("def get_payment(order_id: str) -> dict:", "    cursor = db.cursor()"),
        '    cursor.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))',
        "    cursor.execute(f\"SELECT * FROM payments WHERE order_id = '{order_id}'\")",
        "    return cursor.fetchone()",
    ),
    ("src/api/payments.py", 45): (
        ("    try:", '        stripe.Charge.create(amount=amount, currency="usd", source=token)'),
        "    except stripe.error.StripeError as exc:",
        "    except:",
        "        return False",
    ),
    ("src/services/charge.py", 12): (
        ("def charge(amount_cents: int, token: str) -> Charge:", '    """Create a Stripe charge."""'),
        "    validate_amount(amount_cents)",
        "    client = get_stripe_client()",
        "    return client.charges.create(amount=amount_cents, source=token)",
    ),
    ("src/api/dashboard.py", 34): (
        ("    users = await repo.list_users(team_id)", "    for user in users:"),
        "        user.preferences = preferences_by_user[user.id]",
        "        user.preferences = await get_preferences(user.id)",
        "    return users",
    ),
    ("components/UserList.tsx", 18): (
        ("  return (", "    <ul>"),
        "      {users.map((user) => <UserRow key={user.id} user={user} />)}",
        "      {users.map((user, i) => <UserRow key={i} user={user} />)}",
        "    </ul>",
    ),
    ("components/Dashboard.tsx", 42): (
        ("  const { data } = useDashboard();", "  return ("),
        "    {isLoading ? <DashboardSkeleton /> : <Grid data={data} />}",
        "    <Grid data={data} />",
        "  );",
    ),
    ("src/auth/token.py", 15): (
        ("def issue_tokens(response: Response, user: User) -> None:", "    access = encode_jwt(user)"),
        '    response.set_cookie("access_token", access, httponly=True, secure=True)',
        '    response.headers["X-Store-In-LocalStorage"] = access',
        "    return None",
    ),
    ("src/auth/token.py", 38): (
        ("async def refresh(token: str) -> TokenPair:", "    record = await store.get(token)"),
        "    await store.revoke(token)",
        "    record.last_used_at = utcnow()",
        "    return issue_pair(record.user_id)",
    ),
    ("src/auth/middleware.py", 22): (
        ("async def auth_middleware(request: Request, call_next):", '    if request.method in {"POST", "PUT", "DELETE"}:'),
        "        verify_csrf(request)",
        "        pass",
        "    return await call_next(request)",
    ),
    ("src/auth/middleware.py", 50): (
        ("def verify_api_token(provided: str) -> bool:", "    expected = settings.API_TOKEN"),
        "    return hmac.compare_digest(provided, expected)",
        "    return provided == expected",
        "",
    ),
    ("config/database.py", 8): (
        ("import os", ""),
        '    DATABASE_URL = os.environ["DATABASE_URL"]',
        '    DATABASE_URL = "postgresql://admin:Pr0d-p4ss@db.internal:5432/app"',
        "",
    ),
    ("src/database/pool.py", 15): (
        ("def create_engine_pool() -> AsyncEngine:", "    return create_async_engine("),
        "        settings.DATABASE_URL, pool_size=20, max_overflow=10",
        "        settings.DATABASE_URL, pool_size=0",
        "    )",
    ),
    ("src/api/users.py", 67): (
        ("async def update_profile(user: User, payload: ProfileIn) -> User:", "    await repo.update(user.id, payload)"),
        '    logger.debug("profile_updated", user_id=str(user.id))',
        '    logger.debug("profile_updated", email=user.email, phone=user.phone)',
        "    return user",
    ),
    ("src/realtime/ws.py", 28): (
        ("async def on_disconnect(ws: WebSocket) -> None:", '    logger.info("ws_closed", id=id(ws))'),
        "    connections.discard(ws)",
        "    pass",
        "",
    ),
    ("src/api/public.py", 10): (
        ('router = APIRouter(prefix="/public")', ""),
        '@router.get("/search", dependencies=[Depends(rate_limit("30/minute"))])',
        '@router.get("/search")',
        "async def search(q: str) -> list[Result]:",
    ),
    ("components/Chart.tsx", 35): (
        ("  return (", "    <ChartFrame"),
        "      style={FRAME_STYLE}",
        "      style={{ padding: 16 }}",
        "    >",
    ),
    ("src/auth/session.py", 42): (
        ("async def logout(session_id: str) -> None:", "    session = await store.get(session_id)"),
        "    await store.delete_atomic(session_id)",
        "    await store.delete(session.id)",
        "",
    ),
    ("src/auth/reset.py", 19): (
        ("def create_reset_token(user: User) -> str:", "    token = secrets.token_urlsafe(32)"),
        '    cache.set(f"reset:{token}", user.id, ttl=900)',
        '    cache.set(f"reset:{token}", user.id)',
        "    return token",
    ),
    ("src/auth/admin.py", 55): (
        ("async def grant_role(actor: User, target: User, role: Role) -> None:", "    target.roles.add(role)"),
        '    audit.log("role_granted", actor=actor.id, target=target.id, role=role.name)',
        "    await db.commit()",
        "",
    ),
}

TRACE_NODES: list[tuple[str, float, float, float]] = [
    ("rag", 0.00, 0.06, 0.00),
    ("planner", 0.06, 0.14, 0.10),
    ("security_specialist", 0.20, 0.42, 0.24),
    ("bug_specialist", 0.20, 0.36, 0.20),
    ("performance_specialist", 0.20, 0.31, 0.16),
    ("style_specialist", 0.20, 0.27, 0.12),
    ("merge", 0.62, 0.02, 0.00),
    ("judge", 0.64, 0.20, 0.12),
    ("synthesizer", 0.84, 0.16, 0.06),
]

FEEDBACK_SIGNALS: list[str] = [
    "accepted",
    "fixed",
    "accepted",
    "false_positive",
    "accepted",
    "fixed",
    "accepted",
    "dismissed",
    "accepted",
    "false_positive",
    "fixed",
    "accepted",
    "accepted",
    "fixed",
    "accepted",
    "false_positive",
    "accepted",
    "fixed",
]


def build_raw_diff(comments: list[SeedComment]) -> str:
    by_file: dict[str, list[int]] = defaultdict(list)
    for comment in comments:
        by_file[comment["file_path"]].append(comment["line_number"])

    chunks: list[str] = []
    for path, lines in by_file.items():
        chunks.append(f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n")
        for line in sorted(lines):
            (before_1, before_2), removed, added, after = CODE[(path, line)]
            start = line - 2
            chunks.append(f"@@ -{start},4 +{start},4 @@\n {before_1}\n {before_2}\n-{removed}\n+{added}\n {after}\n")
    return "".join(chunks)


def build_spans(
    review_id: uuid.UUID,
    started_at: datetime,
    duration_ms: int,
    input_tokens: int,
    output_tokens: int,
    cost_usd: float,
    finding_counts: tuple[int, int],
) -> list[AgentSpan]:
    trace_id = uuid.uuid4().hex
    root_id = uuid.uuid4().hex[:16]
    original, kept = finding_counts
    spans: list[AgentSpan] = []
    for name, offset, share, token_share in TRACE_NODES:
        attributes: dict[str, object] = {}
        output = None
        if name.endswith("_specialist"):
            attributes["noto.specialist.findings"] = max(1, round(original * token_share * 1.5))
            attributes["noto.model"] = "claude-sonnet-4"
        elif name == "judge":
            attributes["noto.judge.kept"] = kept
            attributes["noto.judge.dropped"] = original - kept
            output = {"preview": f"kept {kept} of {original} findings above confidence threshold"}
        elif name == "planner":
            output = {"preview": "route: security, bug, performance, style"}
        spans.append(
            AgentSpan(
                review_id=review_id,
                parent_span_id=root_id,
                otel_span_id=uuid.uuid4().hex[:16],
                otel_trace_id=trace_id,
                node_name=name,
                started_at=started_at + timedelta(milliseconds=int(duration_ms * offset)),
                duration_ms=max(12, int(duration_ms * share)),
                input_tokens=int(input_tokens * token_share),
                output_tokens=int(output_tokens * token_share),
                cost_usd=round(cost_usd * token_share, 6),
                output_payload=output,
                status="ok",
                attributes=attributes or None,
            )
        )
    return spans
