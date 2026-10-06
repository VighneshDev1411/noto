# Rebuilding Noto By Hand — A 12-Week AI Engineering Curriculum

You have a working, production-shaped AI product in this repo that you did not write. The goal of this plan is to make it yours: you rebuild it from an empty folder, in dependency order, learning the concept *before* you need it and proving each stage works before moving on.

**Target:** AI Engineer, hireable. **Time:** ~12 weeks. **Starting point:** zero AI engineering knowledge.

---

## 0. How to use this document

**Companion file: [`CONCEPT-PROMPTS.md`](CONCEPT-PROMPTS.md)** — a paste-ready Claude prompt for every concept in this plan, numbered to match the stages here (Stage 5's concepts are prompts 5.1–5.5, and so on). Work each stage as: paste the concept prompts → attempt the file yourself → have Claude review your attempt → retype clean.

### Ground rules (read these twice)

1. **Build in a new directory.** `~/noto2/`. The existing `~/noto/` is your *reference*, not your workspace. If you edit the old repo, you will drift into reading instead of writing.
2. **25-minute rule.** Attempt every file yourself first. Stuck for 25 minutes? *Then* open the reference file, read it, close it, and retype it from memory. Never copy-paste. Retyping from memory is the entire mechanism by which this works.
3. **The existing tests are your specification.** `backend/tests/` has 27 test files. For most stages you copy the test file in *first*, run it, watch it fail, then write code until it passes. This is the single highest-leverage habit in this plan.
4. **One commit per file, one branch per stage.** Your git log becomes your study log.
5. **Keep a `LEARNING-LOG.md`** in your rebuild repo. After every session write three lines: what I built, what confused me, what I'd say in an interview about it. This is where your interview answers come from — not from re-reading code later.
6. **Don't skip the boring stages.** Stage 1–4 have no AI in them. They are the reason the AI stages are possible: an agent with no diff to review and no queue to run on is a toy.

### What "AI engineering" actually is (the four things this project teaches)

| Skill | Where you learn it here | Why it gets you hired |
|---|---|---|
| **Getting structured, reliable output from an LLM** | Stage 5 (tool use), Stage 8 (judge) | Everyone can call an API. Few can make output machine-consumable and trustworthy. |
| **Orchestrating multiple LLM calls into a system** | Stage 7 (LangGraph graph), Stage 6 (queue + worker) | This is the difference between "LLM wrapper" and "agent" in an interview. |
| **Measuring whether the system is any good** | Stage 9 (eval harness) | The rarest skill. Every claim you make ("60% cheaper", "fewer false positives") needs a number behind it. |
| **Seeing inside the system and controlling its cost** | Stage 12 (tracing), Stage 13 (replay) | Debugging prompts blind is the #1 productivity killer. Cost per request is a real product constraint. |

Everything else in this project — FastAPI, Postgres, Next.js — is the vehicle.

### What the system actually does (learn this shape before you write anything)

```
GitHub PR opened
   │
   ▼  webhook (HMAC-verified)
FastAPI ──── enqueues job ────▶ Redis (arq)
   │                              │
   │                              ▼
   │                        Worker picks up job
   │                              │
   │                              ▼
   │                   ReviewerService: fetch PR + diff from GitHub
   │                              │
   │                              ▼
   │        ┌──────────── LangGraph agent ─────────────┐
   │        │  rag → planner → [4 specialists in       │
   │        │  parallel] → synthesizer → judge         │
   │        └──────────────────┬───────────────────────┘
   │                           │ findings
   │                           ▼
   │                  Post GitHub review comments
   │                           │
   │                           ▼
   └──── Next.js dashboard ◀── Postgres (reviews, findings, spans, feedback)
                 ▲
                 └── SSE live updates via Redis pub/sub
```

---

## 1. The 12-week schedule

Assume ~15–20 hrs/week. If you have more, the stages don't change — you just finish sooner and spend the surplus on Stage 18.

| Week | Stages | Theme | You can say in an interview |
|---|---|---|---|
| 0 (2 days) | 0 | Orientation | "Here's the architecture, end to end." |
| 1 | 1–2 | Async Python, FastAPI, Postgres, auth | — (foundation) |
| 2 | 3–4 | Diff parser, GitHub API | "I parse unified diffs and map findings to GitHub review positions." |
| 3 | **5** | **First LLM call: tool use as structured output** | "I use tool definitions, not JSON prompting, to get structured output." |
| 4 | 6 | Webhooks, job queue, the orchestrator | "Reviews run async on a worker; webhooks are HMAC-verified and idempotent." |
| 5–6 | **7** | **LangGraph multi-agent pipeline** | "Parallel specialist fan-out with state reducers, not a chain." |
| 6 | **8** | **LLM-as-judge / confidence filtering** | "A cheap judge model scores findings 0–100 and filters below threshold." |
| 7 | **9** | **Eval harness** | "F1 = X on 20 labelled fixtures. Here's my precision/recall tradeoff." |
| 8 | 10 | RAG with pgvector + embeddings | "Retrieval over past findings, cosine similarity in Postgres, no separate vector DB." |
| 9 | 11–12 | Feedback loop + OpenTelemetry tracing | "Developer replies become few-shot examples. Every node emits a span with cost." |
| 10 | 13–14 | Deterministic replay + autofix PRs | "I can re-run any past review against new prompts and diff the findings." |
| 11 | 15–16 | SSE, metrics API, frontend | "Live review progress over SSE; dashboard shows cost and accuracy trends." |
| 12 | 17–18 | MCP server, deploy, CI + **capstone** | "I added a cost-aware model router and proved it with the eval harness." |

Bold rows are the ones an AI-engineering interview will actually dig into. If you fall behind, protect Stages 5, 7, 8, 9, and 12 at the expense of 14, 15, 16.

---

## 2. Stage 0 — Orientation (Days 1–2)

Do not write code yet. Build the map.

**Read, in this order:**
1. `README.md` — the architecture diagram and feature table.
2. `ROADMAP.md` — what's built (M1–M3) and what isn't (M4+). Your capstone comes from here.
3. `interview-prep/NOTO-INTERVIEW-GUIDE.md` — already written for this project; it's the answer key you're working toward.

**Then trace one request through the code by reading these files in this exact order.** Don't try to understand implementations — just follow the call chain:

```
backend/src/api/v1/webhooks.py       →  entry point
backend/src/services/webhook_handler.py →  validation + enqueue
backend/src/workers/tasks.py          →  the background job
backend/src/services/reviewer.py      →  the orchestrator (the heart)
backend/src/services/claude.py        →  the LLM boundary
backend/src/services/agent/graph.py   →  the agent topology
backend/src/services/agent/nodes/specialists.py  →  where the money is spent
```

**Run it locally** so you know what "working" looks like:

```bash
cd ~/noto
docker compose up -d db redis
cd backend && pip install -e ".[dev]"
python -m alembic upgrade head
python scripts/seed.py          # demo@noto.dev / Demo1234!
uvicorn src.main:app --reload   # http://localhost:8000/docs
```

**Deliverables before you move on:**
- A hand-drawn architecture diagram, drawn from memory, no peeking.
- A 300-word note in `LEARNING-LOG.md`: "How one PR review flows through Noto."
- A list of every question you couldn't answer. That list is your reading list.

---

## 3. Stage 1 — Skeleton: async Python, FastAPI, Postgres (Week 1, days 1–3)

**Goal:** an app that boots, answers `/api/v1/health`, and talks to Postgres.

**Write these files in this order:**

| # | File | What it is |
|---|---|---|
| 1 | `pyproject.toml` | Start with: fastapi, uvicorn, sqlalchemy[asyncio], asyncpg, alembic, pydantic, pydantic-settings, structlog. Add the rest per stage. |
| 2 | `src/config.py` | `Settings(BaseSettings)` — env-driven config |
| 3 | `src/api/v1/health.py` | 6 lines. Your first route. |
| 4 | `src/api/router.py` | Router composition |
| 5 | `src/main.py` | `create_app()`, CORS, `include_router` — **no lifespan yet** |
| 6 | `docker-compose.yml` | `pgvector/pgvector:pg16` + `redis:7-alpine` only |
| 7 | `src/database.py` | async engine, `async_sessionmaker`, `get_db()` dependency |
| 8 | `src/models/base.py` | `Base`, `UUIDMixin`, `TimestampMixin` |
| 9 | `alembic.ini` + `alembic/env.py` | `alembic init`, then point it at your async engine |
| 10 | `alembic/versions/001_initial_schema.py` | users + refresh_tokens tables only |

**Concepts to learn as you go** (look each up when the file forces you to):
- `async`/`await` and the event loop. Why is every DB call awaited? What happens if you call a blocking function inside an async route?
- ASGI vs WSGI.
- FastAPI dependency injection — why `db: AsyncSession = Depends(get_db)` instead of a global session.
- SQLAlchemy 2.0 style: `Mapped[...]` / `mapped_column`, and why `expire_on_commit=False` matters with async.
- Alembic: autogenerate vs hand-written migrations, and why production migrations are hand-checked.

**Verify:** `curl localhost:8000/api/v1/health` returns JSON; `alembic upgrade head` then `alembic downgrade -1` both work.

**Reference when stuck:** `backend/src/config.py`, `backend/src/database.py` (note the Neon SSL `connect_args` handling — that's a real-world scar, read the comment-free code and figure out why it exists).

---

## 4. Stage 2 — Auth (Week 1, days 4–5)

**Goal:** signup, login, guest login, token refresh. Keep it to two days — this is table stakes, not the point of the project.

**Order:** `src/schemas/auth.py` → `src/services/auth.py` → `src/api/deps.py` → `src/api/v1/auth.py`

**TDD:** copy `backend/tests/unit/test_auth.py` and `backend/tests/conftest.py` in first. Note the conftest uses **in-memory SQLite + `aiosqlite`** so tests need no Postgres — understand that trick, it's worth stealing for every project you build.

**Concepts:** bcrypt and why you never store plaintext; JWT structure (header.payload.signature) and what "stateless auth" costs you (you can't revoke an access token — hence short expiry + refresh tokens); why refresh tokens are stored **hashed** in the DB; HttpOnly cookies vs localStorage for token storage and the XSS/CSRF tradeoff.

**Verify:** `pytest tests/unit/test_auth.py` green; signup → login → call a protected route with the bearer token via curl.

**Interview question to answer in your log:** "Why did you build auth yourself instead of using Auth0 or Clerk?" (There is a right answer for a portfolio project and a different right answer for a startup. Know both.)

---

## 5. Stage 3 — The diff parser (Week 2, days 1–3)

This is the first genuinely hard piece of logic in the project, it has zero AI in it, and it is fully covered by 235 lines of tests. Perfect training.

**Files:** `src/utils/diff_parser.py` — and nothing else.

**TDD:** copy `backend/tests/unit/test_diff_parser.py` first. Work test by test. Do not look at the implementation until you've made at least half the tests pass.

**What you're building:** `parse_diff(raw_text) -> list[DiffFile]`, where each file has hunks, each hunk has lines, and each line knows its old line number, new line number, **and its position in the diff**.

**Concepts:**
- The unified diff format: `diff --git`, `@@ -old,count +new,count @@`, `+`/`-`/` ` prefixes, rename detection, binary files.
- **Line number vs diff position.** This is the subtle one and it matters for Stage 4: GitHub's review comment API wants a *position* (the nth line of the diff hunk), not a file line number. Getting this wrong means your comments land on the wrong lines. `find_position_for_line()` is the whole ballgame.
- `StrEnum` and `@dataclass` for modelling.
- `should_skip_file()` — why you don't spend LLM tokens reviewing `package-lock.json`.

**Verify:** all of `test_diff_parser.py` green. Then: `curl -H "Accept: application/vnd.github.v3.diff" https://api.github.com/repos/pallets/flask/pulls/5000 | python -c "..."` and parse a real diff.

**Reference:** `backend/src/utils/diff_parser.py` (236 lines).

---

## 6. Stage 4 — GitHub integration (Week 2, days 4–5)

**Goal:** fetch a real PR and its diff, and be able to post back.

**Order:** `src/schemas/github.py` (`PullRequest`, `ReviewCommentRequest`, `CreateReviewRequest`) → `src/utils/rate_limiter.py` → `src/services/github.py`

Build `GitHubService` methods in this order, not all at once: `get_pull_request` → `get_pull_request_diff` → `create_review` → `post_issue_comment` → (later, for Stage 14) `create_branch`, `update_file`, `create_pull_request`.

**Concepts:**
- `httpx.AsyncClient` with connection reuse; why you don't create a client per request.
- The GitHub diff media type (`Accept: application/vnd.github.v3.diff`) — the API returns raw text, not JSON.
- Link-header pagination.
- Rate limits: `X-RateLimit-Remaining`, and why an agent that fans out needs a limiter.
- Error mapping — wrapping HTTP failures in your own `GitHubAPIError` so callers don't import httpx.

**Verify:** write `scripts/fetch_pr.py` that takes `owner/repo/number`, fetches the diff, parses it with Stage 3, and prints a file/hunk summary. This script becomes your test harness for Stage 5.

---

## 7. Stage 5 — THE FIRST AI STAGE: one LLM call, structured output (Week 3)

This is the conceptual jump. Slow down here. Everything after this is a variation on this stage.

**Files, in order:** `src/schemas/review.py` (`ReviewFinding`, `ReviewResult`) → `src/services/claude.py`

Build `claude.py` in three passes:
1. **Pass 1:** a `SYSTEM_PROMPT` and a plain text call. Ask Claude to review a diff. Read the prose output. Notice you cannot use it programmatically.
2. **Pass 2:** ask for JSON in the prompt. Notice it works ~90% of the time and the 10% breaks your parser. This failure is the lesson.
3. **Pass 3:** define `REVIEW_TOOLS` — a `post_review_comment` tool with a JSON Schema input, and parse `tool_use` blocks from the response. Now every finding has `file_path`, `line_number`, `severity` (enum), `category` (enum), `body`. Structure is enforced by the API, not by hope.

**TDD:** `backend/tests/unit/test_claude_service.py`.

**Concepts — this is the densest list in the plan:**
- Messages API shape: `system` vs `messages`, `max_tokens`, content **blocks** (a response is a list of blocks, not a string).
- **Tool use as structured output.** A "tool" here executes nothing — you're using the tool schema purely as an output contract. This is the single most important idea in the stage.
- `strict: true` on a tool definition guarantees the input validates exactly against your schema. Use it.
- The modern alternative: `output_config.format` with a JSON Schema (structured outputs) when you want the *whole response* shaped, versus tools when you want *N of something*. Know when each fits.
- **Token accounting and cost.** `response.usage.input_tokens` / `output_tokens`. Cost = tokens × price ÷ 1M. Write this math yourself; you'll reuse it in every node.
- Prompt design that matters: a severity taxonomy, and an explicit **"do NOT comment on"** section. Negative instructions are what separate a usable reviewer from a nitpick machine.
- Failure modes you must handle: hallucinated line numbers, a tool call with missing fields, no tool calls at all.

> ### Modernization note — do this here, deliberately
> The reference code pins `claude-sonnet-4-20250514` and `claude-haiku-4-20250514`, and hardcodes prices like `_INPUT_COST = 3.0`. Both are stale. Current models and first-party pricing per million tokens:
>
> | Model | ID | Input | Output |
> |---|---|---|---|
> | Opus 5 | `claude-opus-5` | $5 | $25 |
> | Sonnet 5 | `claude-sonnet-5` | $3 | $15 |
> | Haiku 4.5 | `claude-haiku-4-5` | $1 | $5 |
>
> Build **your** version with current IDs and a single pricing table in `config.py` instead of magic numbers scattered across five node files. Then in your log, write down why the original was wrong: hardcoded per-file cost constants drift silently and make every cost number in the dashboard a lie. That's a real finding about your own reference code, and interviewers love it.

**Verify:** `scripts/review_one.py owner/repo 5000` prints severity-sorted findings with a cost figure for a real PR.

**Experiments — run all three, record results in your log:**
1. Same diff, 3 runs. How stable are the findings? (LLMs are not deterministic; feel it.)
2. Delete the "do NOT comment on" block. Count the noise increase.
3. Swap `claude-sonnet-5` → `claude-haiku-4-5`. Compare quality vs cost. This is your first cost/quality datapoint.

---

## 8. Stage 6 — Webhooks, job queue, and the orchestrator (Week 4)

**Goal:** a real GitHub PR triggers a real review that posts real comments — asynchronously.

**Files, in order:**

| # | File | Why now |
|---|---|---|
| 1 | `src/models/repository.py`, `src/models/review.py` | `ReviewJob`, `Review`, `ReviewComment` |
| 2 | `alembic/versions/002_*.py` | those tables |
| 3 | `src/schemas/webhook.py` | GitHub's PR webhook payload (only the fields you need) |
| 4 | `src/utils/security.py` | HMAC-SHA256 signature verification |
| 5 | `src/services/webhook_handler.py` | validate → dedupe → create job → enqueue |
| 6 | `src/api/v1/webhooks.py` | the endpoint (returns 202 immediately) |
| 7 | `src/workers/settings.py` | arq `WorkerSettings`, Redis config |
| 8 | `src/workers/tasks.py` | the job function |
| 9 | `src/services/reviewer.py` | **the orchestrator** — write this last, it's the biggest file |
| 10 | `src/main.py` lifespan | Redis pool + embedded worker |

**Concepts:**
- **Why a queue at all:** GitHub webhooks time out in seconds; a review takes 30–90s. Accept fast, work slow. This is the shape of every real LLM product.
- HMAC signature verification with `hmac.compare_digest` — and why `==` is a timing vulnerability.
- Idempotency: the same webhook gets delivered twice. Your handler must not double-review.
- Job status as a state machine: `pending → running → completed | failed`.
- Chunking: a 100-file PR won't fit in one context window. `_chunk_diff_files()` splits by byte budget.
- **Mapping findings back to GitHub.** This is where Stage 3's position math pays off, plus a nearest-line fallback when the exact line isn't in the diff.
- `REQUEST_CHANGES` vs `COMMENT`, and the 422 "can't request changes on your own PR" fallback — a real API constraint you only learn by hitting it.
- Embedded worker vs separate worker process (`main.py` runs arq inside the FastAPI lifespan). Know the tradeoff: one less service to pay for, but the API and the worker now share CPU and scale together.

**TDD:** `tests/unit/test_webhook_validation.py`, `tests/integration/test_webhook_endpoint.py`, `tests/integration/test_review_pipeline.py`.

**Verify end to end:** create a throwaway GitHub repo, expose your local server (`ngrok http 8000` or `smee`), register the webhook, open a PR with a deliberate SQL injection in it, and watch a review appear on the PR. **This is the moment the project becomes real.** Screenshot it.

---

## 9. Stage 7 — The LangGraph multi-agent pipeline (Weeks 5–6)

The centerpiece. Take two weeks. Build it incrementally — a working 2-node graph beats a broken 8-node graph.

**Order — each step should run before you write the next:**

| # | File | Concept it teaches |
|---|---|---|
| 1 | `src/services/agent/state.py` | `AgentState` TypedDict + `Annotated[list, operator.add]` reducers |
| 2 | `src/services/agent/prompts/security.py` | A focused, single-domain system prompt |
| 3 | `src/services/agent/nodes/specialists.py` (security only) | A node is just `async def f(state, config) -> dict` |
| 4 | `src/services/agent/graph.py` (2 nodes: security → END) | `StateGraph`, `add_node`, `add_edge`, `compile()` |
| 5 | prompts for `bug`, `performance`, `style` | Prompt specialization — why 4 focused reviewers beat 1 generalist |
| 6 | specialists generalized to 4 | Sharing one `_run_specialist` body across domains |
| 7 | `nodes/planner.py` | A cheap model choosing which specialists to run = cost routing |
| 8 | `graph.py` + `add_conditional_edges` + `Send` | **Parallel fan-out (map-reduce)** |
| 9 | `nodes/synthesizer.py` | Dedup by `(file, line)`, severity precedence, summary generation |
| 10 | `src/services/agent/service.py` | `AgentService.run_review()`, dependency injection via `RunnableConfig` |
| 11 | wire into `claude.py` behind `AGENT_ENABLED` | Feature-flagging a rewrite |

**Concepts — the interview gold:**
- **Graph vs chain.** A chain is linear. A graph lets you fan out to 4 specialists concurrently, then fan back in. Latency becomes max(specialists), not sum(specialists).
- **State reducers.** Four nodes write `specialist_results` at once. `Annotated[list[...], operator.add]` tells LangGraph to concatenate instead of overwrite. Understand this deeply — it's the #1 thing people get wrong with LangGraph, and it's *why* you need a state machine rather than four `await`s.
- `Send(node_name, state)` for dynamic fan-out — the planner decides at runtime how many specialists exist.
- **Dependency injection through `config["configurable"]`** — the Anthropic client, DB session, and services are passed in, not imported. That's what makes nodes unit-testable.
- **Per-node model selection.** Planner and judge on Haiku, specialists on Sonnet. Cost-aware architecture, not an afterthought.
- **Graceful degradation.** Every node catches its own exceptions and returns a safe fallback (planner falls back to "run all domains"). One flaky LLM call must not kill a review. Note the cost of this: broad `except Exception` hides real bugs — know the tradeoff and mention it.
- **Prompt caching.** All four specialists send the same large system prompt + the same diff. Read about `cache_control` breakpoints and compute what caching would save you. (The reference implementation doesn't do this. That's an improvement you can own.)

**TDD:** `tests/unit/test_agent_nodes.py`, `tests/unit/test_synthesizer.py`, `tests/integration/test_agent_pipeline.py`.

**Experiments:**
1. Disable the planner (always run all 4). Compare cost per review. That number is your "planner saves X%" claim.
2. Print findings *before* the synthesizer. Count the duplicates. That's your "why synthesize" answer.
3. Time a sequential version vs the parallel graph on the same PR.

---

## 10. Stage 8 — LLM-as-judge: filtering false positives (end of Week 6)

**Goal:** a cheap second model scores every finding 0–100 and drops the noise.

**Order:** `prompts/judge.py` → `nodes/judge.py` → add `synthesizer → judge → END` to the graph → migration adding `confidence_score` to `review_comments` → thread the score through `reviewer.py`.

**Concepts:**
- **LLM-as-judge.** A second, cheaper model evaluates the first model's output. The key insight: *judging is easier than generating*, so a smaller model can police a bigger one.
- Scoring via a tool with an array input (`score_findings` with `finding_index`, `confidence`, `reasoning`) — structured output again, now for evaluation.
- **Giving the judge context.** `_extract_hunk_context()` pulls the actual code around the flagged line. A judge with no code to look at is a coin flip.
- **Threshold tuning as a precision/recall dial.** Threshold 0 = keep everything (high recall, noisy). Threshold 70 = keep only confident findings (high precision, misses bugs). There is no correct value — only a chosen tradeoff you can defend.
- A subtle default worth arguing about: unscored findings default to confidence 100 (kept). Is fail-open right here? Decide, and be able to defend it.

**TDD:** `tests/unit/test_judge.py`.

**Experiment:** run the same PR at thresholds 0 / 40 / 70. Log what gets filtered at each level and whether the filtered items were actually wrong. **You now have a real opinion backed by observation** — that is what a senior AI engineer sounds like.

---

## 11. Stage 9 — The eval harness (Week 7)

The most valuable week in this plan. Until now you've been *guessing* whether changes help. This stage replaces guessing with numbers.

**Order:**

| # | File | What it does |
|---|---|---|
| 1 | `eval/schemas.py` | `Fixture`, `ExpectedFinding`, `FindingMatch`, `CaseResult`, `RunSummary` |
| 2 | `eval/fixtures/synthetic/*.json` | **Write 5 by hand yourself** before porting the rest |
| 3 | `eval/matcher.py` | Greedy matching: predicted finding ↔ expected finding |
| 4 | `eval/scoring.py` | precision, recall, F1, FP rate, p50/p95 latency |
| 5 | `eval/runner.py` | run the agent over fixtures, collect results |
| 6 | `eval/run.py` + `eval/__main__.py` | CLI: `python -m eval.run --suite v1` |
| 7 | `eval/stub_rag.py` | No-op RAG so eval runs don't need pgvector |
| 8 | `src/models/eval.py` + migration | `eval_runs`, `eval_results` |
| 9 | `eval/persistence.py` | persist runs; write JSON snapshots |

**Write your own fixtures first.** Craft a small diff with a known SQL injection and hand-label the expected finding: file, line, severity, category. Doing this five times teaches you more about evaluation than reading any paper. The reference has 20 synthetic fixtures in `backend/eval/fixtures/synthetic/` (`bare_except.json`, `command_injection.json`, `benign_refactor.json`, …) — note that `benign_refactor.json` expects **zero** findings. Negative fixtures are how you measure false positives.

**Concepts:**
- **Ground truth and labelling.** The bottleneck in every eval is labelled data, not code.
- **Matching with tolerance.** The model says line 42, the label says line 41. Exact-match scoring would call that a miss. Line-tolerant greedy matching is the fix — and choosing the tolerance is a judgment call you should be able to defend.
- **Precision / recall / F1.** Precision = of what I flagged, how much was real. Recall = of what was real, how much did I flag. F1 = harmonic mean. Say these out loud until they're automatic.
- **False-positive rate** — the metric that actually decides whether developers keep your bot installed.
- p50/p95 latency and cost per PR: quality is not the only axis.
- **Snapshot baselines and regression gating.** Commit a baseline run; fail CI if F1 drops. This is how you change prompts without fear.

**TDD:** `tests/unit/test_eval_matcher.py`, `tests/unit/test_eval_scoring.py`, `tests/integration/test_eval_runner.py`.

**Deliverable — the single most quotable artifact of this project:** run the harness and write in your log: *"Baseline: precision 0.XX, recall 0.XX, F1 0.XX, FP rate 0.XX, $0.0X/PR, p95 Xs, on 20 fixtures."* Then re-run with the judge disabled and record how those numbers move. You now have an evidence-backed story about false-positive filtering.

---

## 12. Stage 10 — RAG: embeddings and pgvector (Week 8)

**Goal:** the agent remembers patterns from past reviews and injects them as context.

**Order:** `src/models/agent_knowledge.py` (with `Vector(1024)`) → migration (`CREATE EXTENSION vector`, table, index) → `src/services/rag.py` → `src/services/agent/nodes/rag.py` → add `START → rag → planner` to the graph.

**Concepts:**
- **Embeddings.** Text → a 1024-dim vector where "close" means "semantically similar". Not a search index — a geometry.
- **Cosine distance in SQL.** pgvector's `<=>` operator; `1 - (embedding <=> query)` = similarity. You are writing raw SQL here for a reason — understand why the ORM can't express it cleanly.
- **Indexing.** HNSW vs IVFFlat: build time vs recall vs query speed. Note migration `005_fix_rag_index.py` exists in the reference — go find out what was wrong with the first index. Reading a fix migration is free education.
- **What to store.** Not whole PRs — individual findings, as reusable "patterns". Choosing your unit of retrieval is the core RAG design decision.
- **Dedup by similarity threshold.** Before inserting, check whether a near-identical pattern already exists (`similarity > 1 - threshold`). Without this, your knowledge base fills with the same finding 500 times.
- Validating embedding dimension and finiteness before insert — cheap defense against a silently broken embedding provider.
- **The "why not Pinecone?" answer:** one database, transactional consistency with your relational data, no extra service. Know the limits of that answer too (scale, specialized index types).

**TDD:** `tests/unit/test_rag_service.py`.

**Experiment:** run your Stage 9 eval harness with RAG on and off. Does retrieval actually improve F1? **Be prepared for the answer to be "barely".** Reporting an honest negative result is a stronger interview signal than claiming a win you can't prove.

---

## 13. Stage 11 — The feedback loop (Week 9, days 1–3)

**Goal:** developer reactions to review comments make the next review better. This is the "self-improving system" story.

**Order:** `ReviewFeedback` model + migration → `src/services/feedback_handler.py` (classify a reply as accepted / false_positive / fixed) → `src/services/feedback_examples.py` (few-shot + negative examples + accuracy metrics) → inject into the specialist prompt → handle `issue_comment` webhooks → the feedback API endpoint.

**Concepts:**
- **Human-in-the-loop as a data flywheel.** Every developer reply is a free label. Most teams throw these away.
- **Few-shot injection.** Accepted findings become "good examples" in the next prompt; false positives become "DO NOT flag patterns like these". You are editing the prompt with production data.
- **Suppression.** `AgentKnowledge.suppressed = true` removes a pattern from retrieval. A kill switch for a bad pattern.
- Signal classification: the reference uses regex (`_FALSE_POSITIVE_RE` etc.). **This is the weakest code in the project.** Regex on human prose is brittle — "this is definitely not wrong" will misclassify. Build it with regex first so you feel the pain, then replace it with a cheap Haiku classifier and measure the difference with your eval harness. That upgrade is entirely yours to claim.

**TDD:** `tests/unit/test_feedback.py`, `tests/unit/test_feedback_examples.py`, `tests/integration/test_phase3_pipeline.py`.

---

## 14. Stage 12 — Observability: OpenTelemetry tracing (Week 9, days 4–5)

**Goal:** see inside every agent run — per-node duration, tokens, cost, and input/output previews.

**Order:** `src/observability/tracing.py` (`DBSpanProcessor`, `node_span`, `record_run`, `flush_spans`, `trim_payload`) → `src/models/agent_span.py` + migration → wrap every node with `async with node_span(...)` → `src/schemas/trace.py` → `GET /reviews/{id}/trace`.

**Concepts:**
- **Traces and spans.** A trace is one review; a span is one node. Parent/child relationships give you the tree.
- **Context propagation** — how a span nested inside an async task knows its parent.
- **A custom `SpanProcessor`.** OTel normally ships spans to Jaeger/Datadog; here `on_end` writes them to Postgres so the product's own UI can show them. Knowing you can do this is a differentiator.
- **Cost attribution per node.** Now you can answer "which node is eating my budget?" with data instead of a guess. (Usually: the specialists, because they carry the full diff.)
- **Payload trimming** (4KB cap). Storing every full prompt would balloon your DB. Understand the tradeoff you're making when you truncate.
- Post-hoc flush vs live streaming of spans: why collect in memory and write once at the end.

**TDD:** `tests/unit/test_db_span_processor.py`.

**Verify:** run a review, then `GET /api/v1/reviews/{id}/trace` and read the per-node cost breakdown. Put those numbers in your log — "planner is 2% of cost, specialists are 89%" is a great thing to be able to say.

---

## 15. Stage 13 — Deterministic replay (Week 10, days 1–2)

**Goal:** re-run any past review against your current prompts and diff the findings. This is how you change prompts with confidence.

**Order:** migration adding `input_snapshot` to `reviews` → store `{pr_title, pr_body, raw_diff}` in `reviewer.py` → `src/schemas/replay.py` → `POST /reviews/{id}/replay` → `eval/replay.py` CLI.

**Concepts:**
- **Reproducibility.** LLMs are non-deterministic, so "deterministic replay" means *identical inputs*, not identical outputs. Be precise about that in an interview — it's a trap question.
- **Input snapshotting.** You store the exact diff because the PR will change under you.
- **Finding diffing:** new / removed / changed-severity, keyed on `(file, line, category)`.
- **Prompt regression testing** — the bridge between Stage 9 (offline fixtures) and production (real past PRs).

**Verify:** replay a review, change one word in a specialist prompt, replay again, read the diff.

---

## 16. Stage 14 — Autofix PRs (Week 10, days 3–5)

**Goal:** the agent opens a PR that fixes what it found.

**Order:** `src/services/suggestion.py` (parse ` ```suggestion ` blocks) → `src/services/autofix.py` → `AutoFixPR` model + migration → `src/workers/autofix_task.py` → the endpoints.

**Concepts:**
- GitHub's ` ```suggestion ` block format — one-click apply, no extra API needed.
- A second tool, `suggest_code_fix`, with a `suggested_code` field. Note how the reference folds the suggestion into the comment body rather than modelling it separately — a shortcut with consequences; spot them.
- **Applying multiple patches bottom-to-top.** Edit line 10 then line 50 and you're fine; edit line 50 then line 10 and your offsets are wrong. Classic off-by-many bug.
- Git operations purely over the REST API: create branch → update file (needs the blob SHA) → open PR. No local clone.
- Status tracking as a state machine, because this job partially fails in interesting ways.

**TDD:** `tests/unit/test_suggestion.py`, `tests/unit/test_autofix.py`.

---

## 17. Stage 15 — SSE + metrics API (Week 11, days 1–2)

**Order:** `src/services/events.py` (Redis pub/sub publisher + subscriber) → `src/api/v1/events.py` (`StreamingResponse`, `text/event-stream`) → `src/api/v1/metrics.py` (overview / trends / repositories / feedback / accuracy) → `src/api/v1/reviews.py` (list, get, diff).

**Concepts:** SSE vs WebSocket (one-way is simpler and survives proxies better); why `EventSource` can't send headers, so the token goes in the query string — and what that costs you security-wise; Redis pub/sub for fan-out from worker → API; SQL aggregation for metrics instead of computing in Python.

---

## 18. Stage 16 — Frontend (Week 11, days 3–7)

> **Before writing any Next.js:** `AGENTS.md` in this repo says the installed Next.js may differ from what you've read online — check `frontend/node_modules/next/package.json` for the version (currently 14.2.35) and read the relevant guide in `node_modules/next/dist/docs/` rather than trusting a blog post.

**Order — vertical slices, each one visibly working before the next:**

1. `package.json`, `tsconfig.json`, `tailwind.config.ts`, `postcss.config.mjs`, `next.config.mjs`
2. `src/app/globals.css`, `src/app/layout.tsx`
3. `src/types/api.ts` — mirror your Pydantic schemas in TypeScript
4. `src/lib/api.ts` — fetch wrapper with bearer token + 401 refresh retry
5. `src/lib/auth.tsx` — `AuthProvider` context
6. `src/components/ui/*` — button, card, input, badge, skeleton, dialog, select
7. `src/app/(marketing)/login/page.tsx` + `src/components/auth/auth-form.tsx`
8. `src/app/dashboard/layout.tsx` + `src/components/layout/sidebar.tsx` (route guard)
9. `src/app/dashboard/page.tsx` + `stats-cards`, `recent-reviews`
10. `src/app/dashboard/reviews/page.tsx` + `review-table`, `status-badge`
11. `src/app/dashboard/reviews/[id]/page.tsx` + `finding-card`, `diff-view`, `diff-file`
12. `src/lib/sse.ts` + `live-indicator` — the review updates while you watch
13. `trace-view`, `trace-timeline`, `span-card` — your Stage 12 data, visualized
14. `src/app/dashboard/metrics/page.tsx` + Recharts charts
15. `src/app/dashboard/repositories/page.tsx` + `add-repo-dialog`
16. `replay-button`, `replay-diff`, `autofix-button`
17. `src/app/(marketing)/page.tsx` — the landing page, last

**Concepts:** App Router and route groups (`(marketing)` doesn't appear in the URL); Server vs Client Components and why anything with `useState`/`useEffect` needs `"use client"`; context for auth; `EventSource` lifecycle in `useEffect` (and cleanup — a leaked EventSource reconnects forever); token refresh without an infinite loop.

---

## 19. Stage 17 — MCP server, deployment, CI (Week 12, days 1–3)

**Order:** `src/mcp_server.py` → `Dockerfile` → deployment config → `.github/workflows/ci.yml`.

**Concepts:**
- **MCP (Model Context Protocol)** — expose your review history as tools any MCP client (including Claude Code) can call: `list_repositories`, `get_review_history`, `search_similar_findings`. Understand the difference between *your agent calling tools* and *your app being a tool for someone else's agent*. Both directions matter in 2026.
- Multi-stage Docker builds; running Alembic on deploy (release command vs pre-deploy hook).
- Health checks and what a readiness probe should actually test.
- CI: ruff + mypy + pytest with a coverage gate; Postgres and Redis as service containers.

**Reality check on the reference deployment:** the live backend is currently down and its Upstash Redis instance has been deleted. Don't treat the existing deploy as a model of good operations — treat it as the reason you'll add an uptime check and a "what happens when Redis disappears" answer to your own build.

---

## 20. Stage 18 — Capstone: make it yours (Week 12+)

Everything above is a rebuild. **This is the part that makes you an AI engineer rather than someone who retyped an AI product.** Pick two, build them with no reference implementation, and prove them with your Stage 9 eval harness.

| Option | What you build | The claim it earns you |
|---|---|---|
| **A. Cost-aware model router** (ROADMAP M4) | `services/agent/router.py`: diff <50 LOC → Haiku; security-sensitive paths → Opus; else Sonnet. | "F1 within 2% of all-Sonnet at 40% of the cost — measured, not estimated." |
| **B. Multi-turn tool-using specialists** (M7) | Specialists get real tools: `read_file`, `grep_repo`, `git_blame`. Budget-capped ReAct loop. | "My specialists investigate beyond the diff. This is a real agent, not one-shot classification." |
| **C. Prompt-injection defense** (M9) | A guardrail node that detects instructions hidden in diffs, plus an adversarial fixture set. | "I threat-modelled an agent that reads untrusted input." Rare and very hireable. |
| **D. Self-improving loop** (M5) | Weekly cron: cluster false positives by embedding, auto-generate negative examples, track FP rate over time. | "The system gets measurably better every week without me editing prompts." |

**Recommended pair: A + C.** A is a clean, measurable cost story; C is a security story almost no candidate has. B is the most impressive but also the most work.

For each capstone: write the eval fixtures *first*, record the before number, build, record the after number. Before/after with a methodology is the strongest thing you can put in front of an interviewer.

---

## 21. Concept mastery checklist

Tick these when you can explain them to someone else without notes. This is your interview readiness gauge, not your progress bar.

**LLM fundamentals**
- [ ] Tokens, context windows, why cost scales with input not just output
- [ ] System vs user messages; content blocks
- [ ] Tool use as a structured-output contract (vs JSON prompting, vs `output_config.format`)
- [ ] `strict: true` and schema validation guarantees
- [ ] Temperature/determinism — and that "same input" ≠ "same output"
- [ ] Adaptive thinking and the `effort` parameter as a quality/cost dial
- [ ] Prompt caching: what invalidates a cache prefix, and why order matters
- [ ] Cost math per model, from memory

**Agent architecture**
- [ ] Graph vs chain vs single call — and when each is correct
- [ ] State reducers and concurrent writes
- [ ] Dynamic fan-out (`Send`) and fan-in
- [ ] Per-node model selection
- [ ] Graceful degradation, and the cost of broad exception handling
- [ ] LLM-as-judge and why judging is cheaper than generating
- [ ] Multi-turn tool loops vs one-shot (capstone B)

**Retrieval**
- [ ] Embeddings as geometry, not search
- [ ] Cosine similarity, HNSW vs IVFFlat
- [ ] Choosing the unit of retrieval
- [ ] Dedup by similarity threshold
- [ ] pgvector vs a dedicated vector DB — both directions of the argument

**Evaluation and observability**
- [ ] Precision, recall, F1, false-positive rate — instantly
- [ ] Ground-truth labelling and why it's the bottleneck
- [ ] Tolerant matching and why exact match is wrong here
- [ ] Regression gating on a baseline snapshot
- [ ] Traces, spans, per-node cost attribution
- [ ] Deterministic replay and prompt regression testing

**Production engineering**
- [ ] Why LLM work belongs on a queue
- [ ] HMAC webhook verification and idempotency
- [ ] Async Python: event loop, blocking calls, connection pools
- [ ] SSE vs WebSocket
- [ ] Migrations, health checks, CI gates

---

## 22. Practical notes

**API spend.** Budget $30–60 for the whole 12 weeks. Keep it low by: using `claude-haiku-4-5` for every development loop and only switching to Sonnet for final quality runs; caching fixture diffs on disk so eval runs don't re-fetch from GitHub; capping `max_tokens`; running the full eval suite sparingly (it's ~20 agent runs per invocation).

**Traps that will cost you a day each if you don't know them:**
- Forgetting `"use client"` on a component with hooks → cryptic Next.js build error.
- Blocking I/O inside an async route → the whole server stalls under load and you won't notice locally.
- `expire_on_commit=True` (the default) with async SQLAlchemy → mysterious `MissingGreenlet` errors when you touch an attribute after commit.
- Diff **position** vs line number → comments land on wrong lines, and GitHub's error message won't tell you why.
- Applying multiple code patches top-to-bottom → every fix after the first lands in the wrong place.
- A leaked `EventSource` in `useEffect` without cleanup → reconnect storm.
- Trusting `pytest` green as proof the agent works: the test suite sets `AGENT_ENABLED=False`. The agent path is **not** covered by unit tests. That's a gap — filling it is a legitimate contribution.

**When you feel lost:** go back to the one-request trace from Stage 0. Every file in this project is one step in that path. If you can place a file on that path, you understand why it exists.

---

## 23. Session-start ritual

Every time you sit down:

1. Open `LEARNING-LOG.md`, read your last entry.
2. Name the one file you're writing today, out loud.
3. Paste the Tutor Preamble from `CONCEPT-PROMPTS.md` into a fresh Claude session, then the concept prompts for today's file. Read, ask follow-ups, answer the quiz questions.
4. Copy in its test file (if one exists) and run it — watch it fail.
5. Write code until it passes. **Attempt for 25 minutes before asking for code**; then use Reusable Prompt B to have your attempt reviewed against the reference.
6. Retype clean from memory. Commit. Add three lines to the log: built / confused by / would say in an interview.

Twelve weeks of that, and the answer to "tell me about this project" stops being a recital and becomes a description of something you built.
