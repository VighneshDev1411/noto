# Concept Prompts — the paste library

Companion to `AI-ENGINEER-REBUILD-PLAN.md`. One prompt per concept, organized by stage. Paste the **Tutor Preamble** once at the start of a Claude session, then paste any concept prompt below it.

Paths assume the reference repo is at `~/noto` and your rebuild is at `~/noto2`.

---

## The loop (use this, not a shortcut version of it)

```
1. UNDERSTAND   → paste the concept prompt. Read, ask follow-ups until it clicks.
2. ATTEMPT      → close Claude. Write the file yourself. Badly is fine.
3. COMPARE      → paste Prompt B (review my attempt). Now the explanation lands
                  on code you already fought with.
4. REWRITE      → retype from memory, clean.
```

**Step 2 is not optional.** If you go understand → ask for code → retype, you are transcribing, and transcription feels like learning while producing almost none. The struggle in step 2 is what makes step 3 stick: you're no longer reading an explanation, you're reading the answer to a question you already have. Keep it to 25 minutes, then move on to step 3 regardless of how far you got.

---

## Reusable prompt A — Tutor Preamble (paste once per session)

```text
You are tutoring me in AI engineering. Context on me:

- Strong enough at general programming to read code, but new to: async Python,
  LLM APIs, agent orchestration, RAG, and LLM evaluation.
- I am rebuilding an existing production-shaped codebase by hand to learn it.
  Reference repo: ~/noto (read files from it freely).
  My rebuild: ~/noto2 (this is where I write code).
- My goal is to be hireable as an AI engineer and to be able to defend every
  design decision in an interview.

How I want you to teach:
- Explain the mechanism, not just the API surface. I want to know what is
  actually happening underneath.
- Always cover: why this exists, what breaks without it, what the alternatives
  are, and what tradeoff was made.
- Use the real code in ~/noto as the example. Cite file:line.
- Do NOT write my implementation for me unless I explicitly ask. I will attempt
  it first.
- End every explanation by asking me 2-3 questions that would catch it if I only
  half-understood. Wait for my answers and correct them.

Confirm you've got this in one line, then wait for my first concept question.
```

---

## Reusable prompt B — Review my attempt (after step 2)

```text
I attempted <FILE> myself without looking at the reference. Here's my version:

<paste your code>

Do this in order:
1. Does it actually work? Name the bugs, worst first, with the input that breaks it.
2. Diff it against ~/noto/<reference path> conceptually — what did the reference
   handle that I didn't, and why does that case matter in production?
3. Where is my version genuinely fine or better? Don't flatter me, but don't
   "correct" me toward the reference where mine is equivalent.
4. Now show the reference implementation with a comment on every non-obvious
   line explaining WHY, not what.
5. Give me 3 questions about the parts I got wrong.

Note: comments are for my learning only — the repo convention is no inline
comments, so I strip them when I commit.
```

---

## Reusable prompt C — Concepts not covered here

```text
I'm learning <CONCEPT> as part of rebuilding an AI code-review agent.

1. Explain it from first principles — what problem does it solve, what did people
   do before it existed?
2. Show it in real code from ~/noto (find where it's used; cite file:line). If
   it isn't used there, say so and give a minimal example instead.
3. What are the 3 most common ways people get this wrong?
4. What's the interview question about this, and what does a strong answer
   contain that a weak one misses?
5. Quiz me with 3 questions.
```

---

# Stage 1 — Skeleton: async Python, FastAPI, Postgres

### 1.1 async/await and the event loop

```text
Teach me async Python from the ground up, using ~/noto/backend/src as the example.

1. What is the event loop actually doing? Walk me through what happens between
   `await client.get(url)` and the next line executing.
2. Why is every DB call in ~/noto/backend/src/services/reviewer.py awaited?
3. The dangerous case: what exactly happens if I call a blocking function
   (time.sleep, requests.get, a sync DB driver) inside an async route handler?
   Why does this NOT show up in local testing but destroys a production server?
4. When is async actively the wrong choice — i.e. CPU-bound work?
5. This project fans out 4 LLM calls concurrently. Show me the three ways to do
   that (asyncio.gather, TaskGroup, and what LangGraph does) and the difference
   in failure behavior between them.
```

### 1.2 ASGI, and what FastAPI actually is

```text
Explain the layers under ~/noto/backend/src/main.py.

1. What is ASGI, and what did WSGI make impossible that ASGI enables?
2. `uvicorn src.main:app` — what is uvicorn doing, and what is `app`?
3. Where does FastAPI end and Starlette begin?
4. What does `lifespan` do, and why is `main.py` starting a Redis pool and an arq
   worker in there instead of at import time? What breaks if you do it at import?
5. Quiz me.
```

### 1.3 Dependency injection in FastAPI

```text
Read ~/noto/backend/src/database.py and ~/noto/backend/src/api/deps.py.

1. Explain `db: AsyncSession = Depends(get_db)` — what does FastAPI do per request?
2. Why is `get_db` a generator with try/yield/except instead of a plain function?
   Walk me through the commit-on-success, rollback-on-exception flow.
3. Why not just use one global session? Give me the concrete failure.
4. How does `app.dependency_overrides` in ~/noto/backend/tests/conftest.py exploit
   this design to swap Postgres for in-memory SQLite? Why is that a big deal for
   test speed and CI cost?
5. Quiz me.
```

### 1.4 SQLAlchemy 2.0 async + the `expire_on_commit` trap

```text
Read ~/noto/backend/src/database.py and ~/noto/backend/src/models/base.py.

1. Explain the modern typed style: `Mapped[str]`, `mapped_column`,
   `DeclarativeBase`. What did this replace and why is it better?
2. Explain the session/identity-map/flush/commit lifecycle. What's the difference
   between `flush()` and `commit()`, and why does reviewer.py call flush()
   several times before a single commit()?
3. `expire_on_commit=False` — what goes wrong in async code without it? Show me
   the exact error (MissingGreenlet) and explain why lazy loading after commit is
   illegal in async.
4. Explain the pool settings: pool_size, max_overflow, pool_pre_ping, pool_recycle.
   Why are the production values SMALLER than dev (5 vs 20)? What does a serverless
   Postgres connection limit have to do with it?
5. Quiz me.
```

### 1.5 Alembic migrations

```text
Read ~/noto/backend/alembic/versions/ (11 migrations, 001 through 011).

1. How does Alembic know what to do — explain the revision chain and the
   alembic_version table.
2. autogenerate vs hand-written: what does autogenerate reliably miss?
   (Look at 005_fix_rag_index.py and 011_review_input_snapshot.py as examples.)
3. What makes a migration safe to run against a live table with traffic on it?
   Which of these 11 would have caused downtime on a large table, and why?
4. Why does this project run `alembic upgrade head` as a deploy release command
   rather than at app startup? What's the failure mode of the startup approach
   when you scale to 3 instances?
5. Quiz me.
```

### 1.6 pydantic-settings and configuration

```text
Read ~/noto/backend/src/config.py.

1. Explain what pydantic-settings does that os.environ.get doesn't — validation,
   coercion, defaults, .env loading.
2. Every setting here has a default, including secrets (JWT_SECRET_KEY defaults to
   "change-this-..."). Is that good or dangerous? Argue both sides, then tell me
   what you'd do in production.
3. The module ends with a module-level `settings = Settings()`. What are the
   consequences of that singleton for testability? How do the tests work around
   it (see conftest.py monkeypatch)?
4. Quiz me.
```

---

# Stage 2 — Auth

### 2.1 Password hashing

```text
Read ~/noto/backend/src/services/auth.py.

1. Why bcrypt rather than SHA-256 for passwords? Explain work factor / cost and
   why "slow" is the feature.
2. What are salts, where does bcrypt store them, and what attack do they defeat?
3. Explain the choice of bcrypt vs argon2id in 2026. Which would you pick now?
4. Why does the code pin `bcrypt>=4.0,<4.1`? Find out what broke and tell me what
   that teaches about depending on security libraries.
5. Quiz me.
```

### 2.2 JWT, refresh tokens, and token storage

```text
Read ~/noto/backend/src/services/auth.py, src/api/deps.py, src/api/v1/auth.py.

1. Decode a JWT for me structurally: header.payload.signature. What does the
   signature actually prove, and what does it NOT prove?
2. Stateless auth's core cost: I can't revoke an access token. Explain how the
   15-minute expiry + 7-day refresh token design works around that.
3. Why are refresh tokens stored HASHED in the refresh_tokens table? What attack
   does that mitigate, given they're already random secrets?
4. HttpOnly cookie vs localStorage for the refresh token. Explain the XSS vs CSRF
   tradeoff concretely — what can an attacker do in each case?
5. This app has a guest-login flow (no email, no password). What are the security
   implications, and how would you rate-limit it against abuse?
6. Quiz me.
```

---

# Stage 3 — The diff parser

### 3.1 The unified diff format

```text
Read ~/noto/backend/src/utils/diff_parser.py and its test file
~/noto/backend/tests/unit/test_diff_parser.py.

1. Teach me the unified diff format precisely: the `diff --git` header,
   `@@ -a,b +c,d @@` hunk headers, +/-/space prefixes, and how renames, new files,
   deleted files and binary files are represented.
2. Walk me through parse_diff() as a state machine — what state does it carry
   between lines and why can't this be done with a single regex?
3. Which of these edge cases would break a naive parser: a hunk with no trailing
   count (`@@ -1 +1 @@`), a file whose content contains a line starting with
   "diff --git", a rename with no content change, "\ No newline at end of file"?
4. Quiz me.
```

### 3.2 Line number vs diff position (the one that will bite you)

```text
This is the concept I most need to not get wrong. Read
find_position_for_line() in ~/noto/backend/src/utils/diff_parser.py and
_map_finding_to_github_comment() in ~/noto/backend/src/services/reviewer.py.

1. Define precisely: old line number, new line number, and diff POSITION. Give me
   a worked example with a 3-hunk diff and a table of all three values per line.
2. Why does GitHub's review-comment API want position rather than line number?
   What is position counted relative to?
3. What visibly happens to a user when I pass a line number where a position is
   expected? Why is this hard to notice in testing?
4. reviewer.py has a nearest-line fallback when the exact line isn't in the diff.
   When does that trigger, and what's the risk of commenting on an
   approximately-right line?
5. Quiz me with a diff and ask me for the position of a specific line.
```

### 3.3 Modelling with dataclasses and StrEnum

```text
Read the type definitions at the top of ~/noto/backend/src/utils/diff_parser.py
(LineType, FileStatus, DiffLine, Hunk, DiffFile).

1. Why StrEnum rather than plain string constants or an Enum? What does it buy at
   the JSON/DB boundary?
2. Why @dataclass here but Pydantic BaseModel in src/schemas/? Give me the rule
   for when to use which in a project like this.
3. DiffFile has @property added_lines / deleted_lines. Why compute rather than
   store? When would you flip that decision?
4. Quiz me.
```

### 3.4 Skip heuristics — not spending tokens on noise

```text
Read should_skip_file(), SKIP_EXTENSIONS and SKIP_FILENAMES in
~/noto/backend/src/utils/diff_parser.py.

1. Walk me through the economics: roughly what does it cost to send a 2MB
   package-lock.json to an LLM at current Sonnet pricing? Use the real numbers.
2. Critique this list. What's missing, and what's on it that maybe shouldn't be?
3. MAX_FILES = 50 and MAX_DIFF_BYTES = 100_000 in reviewer.py. How would you pick
   those numbers from evidence rather than vibes?
4. Quiz me.
```

---

# Stage 4 — GitHub integration

### 4.1 httpx async clients and connection reuse

```text
Read ~/noto/backend/src/services/github.py.

1. Why does GitHubService hold one AsyncClient via _get_client() instead of
   creating one per request? Explain connection pooling, TLS handshake cost, and
   what happens to file descriptors if you get this wrong.
2. Explain timeouts properly: connect vs read vs write vs pool. What's the right
   timeout for a GitHub API call, and what's the right one for an LLM call that
   might stream for 3 minutes?
3. Why does close() exist and who is responsible for calling it?
4. Quiz me.
```

### 4.2 The GitHub API: media types, pagination, rate limits

```text
Read ~/noto/backend/src/services/github.py, specifically
get_pull_request_diff(), _paginate(), and ~/noto/backend/src/utils/rate_limiter.py.

1. Explain the `Accept: application/vnd.github.v3.diff` media type — why does the
   same URL return JSON or raw text depending on a header? What is content
   negotiation?
2. Explain Link-header pagination and why cursor/link pagination is used instead
   of ?page=N offsets at scale.
3. Explain GitHub's rate limits (primary vs secondary), the X-RateLimit-* headers,
   and why an agent that fans out needs a limiter that a simple script doesn't.
4. Critique GitHubRateLimiter — is checking `remaining < min_remaining` enough?
   What about concurrent requests racing past the check?
5. Quiz me.
```

### 4.3 Error boundaries around third-party APIs

```text
Read GitHubAPIError and _request() in ~/noto/backend/src/services/github.py, and
the 422 handling in ~/noto/backend/src/services/reviewer.py (create_review).

1. Why wrap httpx errors in my own exception type? What does it buy me at the
   call site, and what does it cost?
2. The 422 "can't request changes on your own pull request" fallback — explain
   what happened here and why it can only be learned by hitting it in production.
3. That handler matches on `"own pull request" in e.message` — a string match on a
   third-party error message. What's the risk, and what's the alternative?
4. Which HTTP failures should be retried, which should fail fast, and what's the
   right retry policy for GitHub specifically?
5. Quiz me.
```

---

# Stage 5 — The first LLM call (the most important stage)

### 5.1 The Messages API from first principles

```text
Read ~/noto/backend/src/services/claude.py.

1. Explain the Messages API request shape: model, max_tokens, system, messages.
   Why is `system` a separate top-level field rather than a message with
   role="system"?
2. The API is stateless — explain what that means for a multi-turn conversation
   and what it costs (you resend everything every turn).
3. A response's `content` is a LIST of blocks, not a string. Why? Enumerate the
   block types this project encounters (text, tool_use, thinking).
4. Explain `stop_reason` and every value I need to handle: end_turn, max_tokens,
   tool_use, refusal, pause_turn. What does my code do wrong if I ignore it?
5. Show me the minimal correct call in Python with the current SDK, and tell me
   which model ID I should use and why.
6. Quiz me.
```

### 5.2 Tool use as structured output — the central idea

```text
This is the single concept I most need to nail.
Read REVIEW_TOOLS in ~/noto/backend/src/services/claude.py and _parse_findings()
in ~/noto/backend/src/services/agent/nodes/specialists.py.

1. Explain the key inversion: these "tools" execute nothing. I'm using the tool
   schema purely as an output contract. Why does that work better than asking for
   JSON in the prompt? What is the model actually constrained by?
2. Walk me through the wire format: what does a tool_use block look like, what is
   tool_use_id for, and why does this project never send a tool_result back?
3. Explain `strict: true` and what guarantee it adds. Should this project use it?
4. Compare three approaches for getting structured output and tell me when each
   is right: (a) tools, (b) output_config.format with a JSON schema,
   (c) prompt-and-parse. This project needs N findings per call — does that change
   the answer?
5. Design critique: the `suggest_code_fix` tool folds its suggestion into the
   comment body as a markdown block rather than keeping it as a separate field.
   What does that shortcut cost later?
6. Quiz me.
```

### 5.3 Prompt design that changes output quality

```text
Read the SYSTEM_PROMPT in ~/noto/backend/src/services/claude.py and the four
domain prompts in ~/noto/backend/src/services/agent/prompts/.

1. The prompt defines a severity taxonomy (critical/high/medium/low/suggestion)
   with examples per tier. Why does an explicit taxonomy produce more consistent
   output than "rate the severity"?
2. There's a "Do NOT comment on" section. Explain why negative instructions are
   load-bearing for a code reviewer specifically, and what happens without it.
3. Compare the generalist SYSTEM_PROMPT against the four specialist prompts. What
   does specialization buy, and what does it cost (4 calls instead of 1)?
4. Modern prompting caveat: recent Claude models follow instructions more
   literally than older ones. Audit these prompts for patterns written for weaker
   models — over-emphasis (CRITICAL/MUST), step-by-step scaffolding, "think step
   by step". What should I remove when I rebuild them?
5. Quiz me.
```

### 5.4 Token accounting and cost modelling

```text
Read the cost math in ~/noto/backend/src/services/claude.py
(CLAUDE_INPUT_COST_PER_MILLION) and in the node files under
~/noto/backend/src/services/agent/nodes/.

1. Explain input vs output tokens, and why input usually dominates cost in this
   application specifically (hint: the diff is sent to 4 specialists plus a judge).
2. Show me the cost formula and compute the real cost of one review of a 500-line
   diff across the current pipeline, per node, using current Claude pricing.
3. Design flaw to critique: pricing constants are hardcoded per node file
   (_INPUT_COST = 3.0 in specialists.py, 0.25 in planner.py, 0.80 in judge.py).
   Two of those don't match any current model's price. What are the consequences
   for every cost number this product reports, and how should I restructure it?
4. Teach me the levers for reducing cost without losing quality: model choice per
   node, prompt caching, effort levels, trimming the diff. Rank them by impact
   for this workload.
5. Explain prompt caching properly — what forms the cache prefix, what
   invalidates it, and how much would this pipeline save given 4 specialists share
   a system prompt and diff?
6. Quiz me.
```

### 5.5 LLM failure modes and non-determinism

```text
Read _parse_findings() in ~/noto/backend/src/services/agent/nodes/specialists.py
and the tool-call validation in ~/noto/backend/src/services/claude.py.

1. Enumerate the ways an LLM call can produce output my code can't use:
   hallucinated line numbers, missing required fields, zero tool calls, truncation
   at max_tokens, a refusal. For each, what should the code do?
2. The code silently skips findings with `line_number <= 0` or an empty body. Is
   silent skipping right? What would you do instead, and how would you know how
   often it happens?
3. Explain non-determinism: same prompt, same model, different output. What causes
   it, what can I control, and why is "set temperature to 0" not the answer on
   current models?
4. Given non-determinism, how do I write a test for an LLM-powered function at
   all? Show me the three strategies (mock the client, snapshot with tolerance,
   statistical eval over N runs) and when each applies.
5. Quiz me.
```

---

# Stage 6 — Queue, webhooks, orchestration

### 6.1 Why LLM work belongs on a queue

```text
Read ~/noto/backend/src/api/v1/webhooks.py, src/services/webhook_handler.py,
src/workers/tasks.py.

1. Explain the timing constraint: GitHub webhook delivery timeout vs a 30-90s
   review. Why is 202-Accepted-then-work-later the only correct shape?
2. Explain arq's model: Redis as the queue, job serialization, the worker polling
   loop, job_timeout, max_tries, and what happens to a job when the worker dies
   mid-execution.
3. Compare arq vs Celery vs a database-backed queue vs a hosted queue for this
   project. What did arq's async-native design buy here specifically?
4. Where does backpressure live in this design? What happens if 100 PRs open at
   once and each review costs $0.30?
5. Quiz me.
```

### 6.2 Webhook security: HMAC and timing attacks

```text
Read ~/noto/backend/src/utils/security.py and its test
~/noto/backend/tests/unit/test_webhook_validation.py.

1. Explain HMAC-SHA256 signature verification step by step: what GitHub signs,
   what I recompute, and why this proves the payload came from GitHub.
2. Why `hmac.compare_digest` and not `==`? Explain the timing attack concretely —
   how does comparison speed leak the signature, and is it realistically
   exploitable over the internet?
3. What else must I verify beyond the signature? (Replay protection, delivery ID
   dedup, event type allowlisting.) Does this project do all of it?
4. What happens if the signature check is wrong in the FAIL-OPEN direction? Walk
   me through what an attacker could do to this app.
5. Quiz me.
```

### 6.3 Idempotency and job state machines

```text
Read ~/noto/backend/src/services/webhook_handler.py and the ReviewJob model in
~/noto/backend/src/models/review.py.

1. Webhooks are delivered at-least-once. Explain the concrete damage of a
   double-delivered PR webhook in this app (duplicate GitHub comments, doubled
   API spend).
2. What's the idempotency key here, and where is the race? Two workers pick up
   duplicate jobs in the same millisecond — what stops them, and is a DB unique
   constraint enough?
3. Explain the status state machine (pending → running → completed | failed) and
   why started_at/completed_at/error_message exist as columns.
4. Design question: the review itself isn't idempotent (it calls an LLM and posts
   to GitHub). What are the options for making a partially-failed review safe to
   retry?
5. Quiz me.
```

### 6.4 The orchestrator: reading a 360-line service

```text
Read ~/noto/backend/src/services/reviewer.py end to end. It's the biggest file in
the project and I need to understand it completely.

1. Give me a numbered walkthrough of review_pr() — every step, in order, with the
   reason each step is where it is.
2. Explain incremental review: when pr_action == "synchronize", it diffs
   last_review.head_sha..pr.head_sha instead of the whole PR, then dedupes against
   previous comments. Why both mechanisms? What breaks with only one?
3. Explain _chunk_diff_files() — the byte-budget chunking. What happens to
   cross-file context when a PR is split into chunks, and what does that cost in
   review quality?
4. Trace the flow of a single finding from LLM tool call → ReviewFinding →
   ReviewCommentRequest → GitHub → ReviewComment row. Where could it get dropped?
5. Critique the transaction boundaries: flush(), commit(), then a separate
   rag.store_findings() with its own commit and a bare rollback. What's the
   failure mode if RAG storage throws?
6. Quiz me.
```

---

# Stage 7 — LangGraph multi-agent pipeline

### 7.1 Graph vs chain vs single call

```text
Read ~/noto/backend/src/services/agent/graph.py.

1. Explain the three architectures and when each is correct: one LLM call, a
   linear chain, a graph. What specifically about code review demands a graph?
2. Draw the topology of this graph for me and explain the latency math: with 4
   specialists at ~20s each, what's the wall-clock difference between sequential
   and parallel?
3. What would I lose by writing this as plain `asyncio.gather` over four
   functions? Be specific — what does LangGraph provide that I'd have to build?
   And be honest about whether it's worth the dependency.
4. What can this graph NOT express that a more complex agent would need (loops,
   retries within a node, conditional re-entry)?
5. Quiz me.
```

### 7.2 State and reducers — the #1 thing people get wrong

```text
Read ~/noto/backend/src/services/agent/state.py very carefully, then the return
values of the four specialists in nodes/specialists.py.

1. Explain AgentState as a TypedDict: how does LangGraph use it, and why a
   TypedDict rather than a Pydantic model or a class?
2. THE key concept: `specialist_results: Annotated[list[SpecialistResult],
   operator.add]`. Four nodes return this key concurrently. Explain exactly what
   happens with and without the Annotated reducer. What does the default
   last-write-wins behavior do to my data?
3. Same question for total_input_tokens / total_cost_usd with operator.add — why
   do these need reducers but `final_findings` doesn't?
4. A node returns a partial dict, not a whole state. Explain the merge semantics.
5. If I wanted "keep the highest-severity result per file" as a merge rule instead
   of concatenation, how would I express that?
6. Quiz me — give me a scenario and ask what the resulting state is.
```

### 7.3 Dynamic fan-out with Send

```text
Read _route_to_specialists() and add_conditional_edges() in
~/noto/backend/src/services/agent/graph.py.

1. Explain `Send(node_name, state)` — how does returning a list of Sends create
   parallel node executions?
2. Why is the fan-out DYNAMIC (driven by state["active_domains"] set by the
   planner) rather than static? What does that enable?
3. Each specialist gets the full state copy. What are the memory implications on
   a large diff, and does LangGraph copy or share?
4. How does fan-in work — what makes the graph wait for all specialists before
   running the synthesizer, and what happens if one specialist raises?
5. Compare this to the map-reduce pattern generally.
6. Quiz me.
```

### 7.4 Dependency injection into nodes via RunnableConfig

```text
Read AgentService.run_review() in ~/noto/backend/src/services/agent/service.py
and how every node reads config.get("configurable", {}).

1. Explain why the Anthropic client, DB session, RAG service and feedback service
   are passed through config instead of imported at module level in each node.
2. How does this make nodes unit-testable? Show me what
   ~/noto/backend/tests/unit/test_agent_nodes.py does with it.
3. Every node then does `if client is None: return fallback`. Is that defensive
   programming or a design smell? Argue both.
4. Compare this to alternatives: a class-based node with constructor injection, a
   context var, a global singleton. Which would you choose and why?
5. Quiz me.
```

### 7.5 Per-node model selection and cost-aware architecture

```text
Read the model settings in ~/noto/backend/src/config.py (AGENT_PLANNER_MODEL,
AGENT_SPECIALIST_MODEL, AGENT_SYNTHESIZER_MODEL, AGENT_JUDGE_MODEL) and how each
node uses its own.

1. Explain the reasoning: why is a cheap fast model right for the planner and
   judge, but not for the specialists?
2. Compute the cost of this pipeline all-Sonnet vs the current mixed assignment,
   for a typical review. Use current pricing.
3. The planner uses an LLM call to decide which specialists to run — it spends
   money to save money. Under what conditions is that net-negative? How would I
   measure it?
4. Teach me the general principle of cascading/routing in LLM systems: cheap model
   first, escalate on uncertainty. Where else in this pipeline could it apply?
5. Quiz me.
```

### 7.6 Graceful degradation (and the cost of `except Exception`)

```text
Look at the try/except in every node under
~/noto/backend/src/services/agent/nodes/.

1. Explain the design: each node catches its own exceptions and returns a safe
   fallback (planner → all domains, rag → empty context, specialist → no
   findings). Why is per-node degradation right for an agent pipeline?
2. Now the critique: these are bare `except Exception` with a warning log and no
   error detail. What bugs does this hide? Tell me how I'd discover that a
   specialist has been silently failing for a week.
3. Rewrite the pattern properly: what should be caught, what should propagate,
   what should be recorded, what should alert?
4. Which failures should retry instead of degrading? What's the right retry policy
   for an Anthropic API call (and does the SDK already do it)?
5. Quiz me.
```

### 7.7 The synthesizer: dedup and merge logic

```text
Read ~/noto/backend/src/services/agent/nodes/synthesizer.py and its test
~/noto/backend/tests/unit/test_synthesizer.py.

1. Why do 4 specialists produce duplicate findings at all? Give me concrete
   examples of an issue that security AND bug would both flag.
2. Explain the dedup key `(file_path, line_number)` and the severity-precedence
   tiebreak. What's wrong with this key — what real duplicate does it miss, and
   what non-duplicate does it wrongly collapse?
3. Design a better merge: how would you dedupe semantically similar findings on
   DIFFERENT lines? (You have embeddings available later in this project.)
4. The summary is generated by a separate LLM call over the deduped findings, with
   a non-LLM fallback. Why summarize with an LLM at all rather than templating?
5. Quiz me.
```

---

# Stage 8 — LLM-as-judge

### 8.1 The judge pattern

```text
Read ~/noto/backend/src/services/agent/nodes/judge.py and
~/noto/backend/src/services/agent/prompts/judge.py.

1. Explain LLM-as-judge from first principles. Why is EVALUATING output easier
   than GENERATING it, and why does that mean a cheaper model can police a more
   expensive one?
2. Walk me through the JUDGE_TOOL schema — scoring an array of findings by index
   in one call. Why one call for all findings instead of one call per finding?
   What's the tradeoff in accuracy vs cost?
3. Explain _extract_hunk_context() — the judge gets the actual code around the
   flagged line. Quantify why: what would a judge with no code to look at
   actually be scoring?
4. Known weaknesses of LLM judges: self-preference bias, position bias,
   score clustering around round numbers, sycophancy. Which apply here, and how
   would I detect them?
5. Alternative designs: a second specialist pass, a rules-based filter, a
   fine-tuned classifier, human review. Compare on cost/latency/accuracy.
6. Quiz me.
```

### 8.2 Thresholds as a precision/recall dial

```text
Read the threshold logic in ~/noto/backend/src/services/agent/nodes/judge.py and
AGENT_JUDGE_THRESHOLD in config.py (default 40).

1. Explain what moving the threshold from 0 → 40 → 70 does to precision and
   recall, in words a product manager would understand.
2. For a code-review bot specifically, which error is worse: a missed real bug, or
   a false positive that wastes a developer's time? Argue it properly — consider
   that false positives get the bot uninstalled.
3. How would I choose 40 from evidence rather than intuition? Design the
   experiment using the eval harness.
4. Critique this line: `confidence = score_map.get(i, 100)` — an unscored finding
   defaults to 100 and is kept. Is fail-open right here? What's the argument for
   fail-closed?
5. Should the threshold be global, per-repository, or learned per-team? What would
   each require?
6. Quiz me.
```

---

# Stage 9 — Evaluation

### 9.1 Why evals exist (read this before writing any eval code)

```text
Read ~/noto/ROADMAP.md section M1, then ~/noto/backend/eval/.

1. Make the case for an eval harness as if I'm resisting building one. What
   decisions am I unable to make without it?
2. Explain the difference between unit tests and evals for an LLM system. Why
   can't pytest do this job?
3. Explain the offline/online distinction: fixtures (Stage 9) vs replay of real
   past reviews (Stage 13) vs production feedback (Stage 11). What does each
   catch that the others miss?
4. What does it mean that eval is the bottleneck skill in AI engineering right
   now? What do teams get wrong?
5. Quiz me.
```

### 9.2 Ground truth and fixture design

```text
Read ~/noto/backend/eval/schemas.py and 3-4 files in
~/noto/backend/eval/fixtures/synthetic/ — include benign_refactor.json.

1. Explain the Fixture/ExpectedFinding shape. What has to be labelled for a
   finding to be scoreable?
2. benign_refactor.json expects ZERO findings. Explain why negative fixtures are
   essential and what metric they drive.
3. Synthetic fixtures (hand-written diffs with planted bugs) vs real OSS PRs with
   hand-labelled findings. Compare what each measures. Note that
   eval/fixtures/oss/ is empty in this repo — what's missing as a result?
4. Help me design 5 fixtures from scratch for: SQL injection, an N+1 query, a
   race condition, a pure rename with no bug, and a subtle off-by-one. For each,
   tell me what makes it a GOOD test rather than a trivially easy one.
5. How many fixtures do I need before my F1 number means anything? Talk to me
   about variance and confidence intervals on 20 samples.
6. Quiz me.
```

### 9.3 Matching predictions to ground truth

```text
Read ~/noto/backend/eval/matcher.py and
~/noto/backend/tests/unit/test_eval_matcher.py.

1. Explain the matching problem: the model says "line 42, high, security", the
   label says "line 41, critical, security". Match or miss?
2. Walk me through the greedy matching algorithm. Where is it suboptimal compared
   to optimal bipartite matching (Hungarian algorithm), and does that matter at
   this scale?
3. Explain the tolerance parameters: line tolerance, _severity_close(),
   _category_match(). For each, what happens if I make it stricter or looser, and
   how do I defend my choice?
4. This is where evals get gamed — loose matching inflates your F1. How would a
   skeptical interviewer probe my matcher, and what would a good answer be?
5. Quiz me with a predicted/expected pair and ask me to score it.
```

### 9.4 Precision, recall, F1, FP rate, percentiles

```text
Read ~/noto/backend/eval/scoring.py.

1. Define precision, recall, and F1 with the TP/FP/FN formulas, then explain each
   in one plain sentence about code review.
2. Why the harmonic mean for F1 rather than arithmetic? Show me a case where they
   disagree meaningfully.
3. Explain false-positive rate as defined here and why it's tracked separately
   from precision for this product.
4. Explain p50 vs p95 latency and why the mean is misleading for an agent
   pipeline with a parallel fan-out.
5. Explain the aggregation choice: averaging per-case metrics (macro) vs pooling
   all findings then computing once (micro). Which does scoring.py do, and which
   should it do?
6. Quiz me — give me raw TP/FP/FN numbers and make me compute everything.
```

### 9.5 Regression gating on baselines

```text
Read ~/noto/backend/eval/persistence.py, the eval_runs/eval_results models in
~/noto/backend/src/models/eval.py, and the snapshot handling in .gitignore
(baseline_* files are kept, *_run.json is not).

1. Explain the workflow: commit a baseline snapshot, then fail CI if F1 drops by
   more than X. What does this unlock psychologically for prompt iteration?
2. Why store runs in Postgres AND write JSON snapshots to disk? What is each for?
3. The run record includes git_sha, model names, and a settings_snapshot. Explain
   why each is required for a number to be reproducible.
4. LLM outputs vary run to run. How do I set a regression threshold that catches
   real regressions without failing CI on noise? Talk me through the statistics.
5. Quiz me.
```

---

# Stage 10 — RAG and embeddings

### 10.1 Embeddings from first principles

```text
Read ~/noto/backend/src/services/rag.py (the _embed and _validate_embedding
methods) and the AgentKnowledge model.

1. Explain what an embedding IS — not "a vector representing meaning", but what
   the model does and why nearby vectors mean similar text.
2. Why 1024 dimensions? What's the tradeoff vs 384 or 3072?
3. Explain input_type="document" vs "query" in the Voyage API and why asymmetric
   embedding models exist.
4. Why voyage-code-3 rather than a general text embedding model for this use case?
5. Explain what _validate_embedding is defending against (wrong dimension,
   NaN/inf) and how a silently broken embedding provider would otherwise corrupt
   the knowledge base.
6. Quiz me.
```

### 10.2 Vector search in Postgres with pgvector

```text
Read the raw SQL in retrieve_patterns() and store_findings() in
~/noto/backend/src/services/rag.py, plus migrations 002 and 005.

1. Explain the `<=>` operator, and the difference between cosine distance, L2
   distance, and inner product. Which does this code use and is it right for
   normalized embeddings?
2. Why is `1 - (embedding <=> :vec::vector)` the similarity? Walk the arithmetic.
3. Why is this written as raw text() SQL instead of via the ORM? What can't
   SQLAlchemy express here?
4. Explain HNSW vs IVFFlat: build time, memory, recall, query speed, and behavior
   as rows are inserted. Which should this table use at 1k rows? At 10M?
5. Read migration 005_fix_rag_index.py, figure out what was wrong with the
   original index, and teach me the lesson.
6. Quiz me.
```

### 10.3 RAG design decisions specific to this project

```text
Read ~/noto/backend/src/services/agent/nodes/rag.py, _build_query_text() and
store_findings() in services/rag.py.

1. THE core design decision: the unit of retrieval here is an individual past
   FINDING, not a PR or a file. Explain why, and what the alternatives would
   retrieve.
2. The query text is built from added lines of the diff, capped at 200 lines /
   4000 chars. Critique that: what gets lost, and would per-specialist domain
   filtering help?
3. Explain the dedup-on-write: before inserting, it checks whether a pattern with
   similarity > (1 - 0.05) already exists. What is this preventing, and what's the
   bug in doing this as N separate queries in a loop?
4. Findings with severity low/suggestion are never stored. Why? What's the risk?
5. Retrieved patterns are injected as plain text into the specialist prompt. How
   would I know whether that injection actually improves output rather than just
   adding tokens? Design the experiment.
6. Quiz me.
```

### 10.4 pgvector vs a dedicated vector database

```text
Argue both sides of this for me, in the context of ~/noto.

1. The case for pgvector: one datastore, transactional consistency with
   reviews/findings, no extra service, no sync job. Make it properly.
2. The case against: index types, scale ceilings, filtered-search performance,
   operational coupling. When does this project outgrow pgvector, with numbers?
3. What would I actually have to build if this moved to Pinecone/Weaviate/Qdrant —
   what new failure modes appear?
4. How do I answer "why not a real vector DB?" in an interview in a way that
   shows I know the limits of my own choice?
5. Quiz me.
```

---

# Stage 11 — Feedback loop

### 11.1 Human feedback as a data flywheel

```text
Read ~/noto/backend/src/services/feedback_handler.py,
services/feedback_examples.py, and the ReviewFeedback model.

1. Explain the flywheel: developer replies to review comments → labelled data →
   better prompts → better reviews → more trust. What's the minimum volume before
   it matters?
2. Explain the three signals (accepted, false_positive, fixed) and how each is
   used differently downstream.
3. Explain few-shot injection concretely: accepted findings become positive
   examples, false positives become "DO NOT flag patterns like these". Why is a
   negative example more valuable per token here?
4. Explain the suppressed flag on AgentKnowledge as a kill switch, and where it's
   enforced in the retrieval query.
5. This is unsupervised label collection from a noisy source. What are the
   failure modes — a developer who dismisses everything, sarcasm, a "fixed" reply
   on a wrong finding?
6. Quiz me.
```

### 11.2 Regex vs a classifier for signal extraction

```text
Read classify_signal() and the regex constants in
~/noto/backend/src/services/feedback_handler.py.

1. Walk me through what these regexes do and rank the inputs they'd misclassify.
   Start with "this is definitely not wrong" and "good catch, but not here".
2. Explain why regex on human prose is structurally the wrong tool — what class
   of problem is this (it's a classification task)?
3. Design the replacement: a Haiku classification call. Give me the prompt, the
   output schema, the cost per call, and the latency budget.
4. How would I MEASURE that the classifier beats the regex? I need labelled
   feedback data — where does it come from, and how much do I need?
5. When is regex actually the right answer? Don't let me over-engineer.
6. Quiz me.
```

---

# Stage 12 — Observability

### 12.1 Traces, spans, and OpenTelemetry

```text
Read ~/noto/backend/src/observability/tracing.py and the AgentSpan model.

1. Teach me the OTel data model: trace, span, span context, parent/child,
   attributes, events. Map each onto this project (one review = ?, one node = ?).
2. Explain context propagation — how does a span created inside an async task
   spawned by LangGraph know its parent? What breaks propagation?
3. Explain the node_span() async context manager: what does it do on enter, on
   exit, and on exception?
4. Why does record_run() collect spans in memory and flush_spans() write them all
   at the end, instead of writing each span as it completes?
5. What would I get from shipping these to Jaeger/Honeycomb instead of Postgres,
   and what would I lose?
6. Quiz me.
```

### 12.2 A custom SpanProcessor — writing traces into your own product

```text
Read DBSpanProcessor in ~/noto/backend/src/observability/tracing.py and its test
~/noto/backend/tests/unit/test_db_span_processor.py.

1. Explain the SpanProcessor interface (on_start, on_end, shutdown, force_flush)
   and where it sits in the OTel SDK pipeline.
2. Why is this the right extension point for "show the user their own agent trace
   in the product UI"? This is an unusual move — explain why it's clever.
3. on_end is a SYNC method but the DB is async. How does the code bridge that,
   and what are the risks (blocking the event loop, dropped spans on crash)?
4. Explain trim_payload() and the 4KB cap. Compute the storage cost of NOT
   trimming, at 1000 reviews/day.
5. What's the privacy implication of storing prompt/response previews, and what
   would I need to do for an enterprise customer?
6. Quiz me.
```

### 12.3 Cost attribution per node

```text
Read the noto.cost_usd / noto.tokens.* span attributes set across
~/noto/backend/src/services/agent/nodes/ and the trace endpoint in
src/api/v1/reviews.py.

1. Explain why per-node cost attribution changes what decisions I can make. Give
   me three optimizations that are only findable with this data.
2. Predict the breakdown before I measure: rank rag/planner/4 specialists/
   synthesizer/judge by share of total cost, and justify each.
3. Cost is computed in each node from token counts and local constants. What's
   the better architecture — a single pricing module, or having the node report
   tokens and something else compute cost? Why?
4. What cost metrics belong on a dashboard for this product: per review, per
   repo, per day, per finding-that-survived-the-judge? Which is most actionable?
5. Quiz me.
```

---

# Stage 13 — Deterministic replay

### 13.1 Reproducibility with a non-deterministic component

```text
Read ~/noto/backend/eval/replay.py, the replay endpoint in
src/api/v1/reviews.py, and the input_snapshot column (migration 011).

1. Precision matters here: "deterministic replay" of an LLM system means
   identical INPUTS, not identical outputs. Explain why, and how I should phrase
   this in an interview so I don't get caught out.
2. Explain input snapshotting: the stored {pr_title, pr_body, raw_diff}. Why store
   the raw diff instead of re-fetching from GitHub at replay time?
3. What ELSE would need snapshotting for a truly faithful replay — prompt
   versions, model IDs, retrieved RAG context, feedback examples? Which does this
   implementation capture, and which does it miss?
4. Explain the finding-diff algorithm: new / removed / changed, keyed on
   (file, line, category). Given run-to-run variance, how do I tell a real
   regression from noise in a single replay?
5. How does replay complement fixture-based eval? What does each catch alone?
6. Quiz me.
```

---

# Stage 14 — Autofix PRs

### 14.1 Suggestion blocks and applying patches

```text
Read ~/noto/backend/src/services/suggestion.py,
services/autofix.py, and workers/autofix_task.py.

1. Explain GitHub's ```suggestion block format and why it's a better UX than
   posting a diff in prose.
2. THE bug to understand: _apply_file_suggestions applies suggestions
   bottom-to-top. Walk me through what happens top-to-bottom with edits on lines
   10 and 50, with exact line numbers, so I never make this mistake.
3. Explain committing via the GitHub REST API with no local clone: get file +
   blob SHA → create branch from base SHA → update file with the SHA → open PR.
   What is the blob SHA for, and what happens if the file changed in between?
4. Enumerate the partial-failure states (branch created but no commit, 3 of 5
   suggestions applied, PR creation fails) and explain how the AutoFixPR status
   column should model them.
5. Safety: an LLM is writing code into a PR. What guardrails would you require
   before enabling this on a real repo? (Look at ROADMAP M8 for the
   sandbox-verified version.)
6. Quiz me.
```

---

# Stage 15 — Realtime and metrics

### 15.1 SSE vs WebSocket, and authenticating EventSource

```text
Read ~/noto/backend/src/services/events.py, src/api/v1/events.py, and
~/noto/frontend/src/lib/sse.ts.

1. Compare SSE and WebSocket on: directionality, protocol, proxy/CDN behavior,
   reconnection, and complexity. Why is SSE right for "review progress updates"?
2. Explain the SSE wire format and what StreamingResponse with
   media_type="text/event-stream" must get right (flushing, keepalive, buffering).
3. The security issue: EventSource can't set headers, so the JWT goes in the query
   string (`?token=...`). Enumerate everywhere that token now leaks (server logs,
   proxy logs, browser history, Referer) and give me three better designs.
4. Explain Redis pub/sub for worker → API fan-out. Why is pub/sub (fire and
   forget) acceptable here, when the job queue needed durability?
5. What happens with 2 API instances behind a load balancer — does this design
   still work? Why or why not?
6. Quiz me.
```

### 15.2 Metrics via SQL aggregation

```text
Read ~/noto/backend/src/api/v1/metrics.py (all five endpoints).

1. Why aggregate in SQL rather than fetching rows and summing in Python? Quantify
   the difference at 100k reviews.
2. Walk me through the trends query — time bucketing, and how it handles days
   with zero reviews.
3. Which of these queries will fall over first as data grows, and what indexes
   would each need? Check whether migration 007_feedback_indexes.py covers them.
4. When should these become materialized views or a nightly rollup table instead
   of live queries? What's the tradeoff for a dashboard?
5. Quiz me.
```

---

# Stage 16 — Frontend

### 16.1 App Router: server vs client components

```text
Read ~/noto/frontend/src/app/layout.tsx, app/(marketing)/layout.tsx,
app/dashboard/layout.tsx. Check the installed Next version first
(frontend/node_modules/next/package.json) and use the docs in
node_modules/next/dist/docs/ rather than your training data.

1. Explain Server Components vs Client Components: where each runs, what each can
   do, and how "use client" marks the boundary.
2. Why does dashboard/layout.tsx need "use client" but app/layout.tsx doesn't?
3. Explain route groups — why does (marketing) not appear in the URL, and what
   problem does it solve here?
4. The auth guard is a useEffect that redirects when there's no token. Explain the
   flash-of-wrong-content problem and how the isLoading state handles it. What
   would middleware do better?
5. Quiz me.
```

### 16.2 Auth state, token refresh, and EventSource lifecycle in React

```text
Read ~/noto/frontend/src/lib/auth.tsx, lib/api.ts, lib/sse.ts.

1. Explain the AuthProvider context pattern — what's stored, what re-renders when
   it changes, and why context rather than prop drilling or a store.
2. Read the 401-refresh-retry logic in api.ts. Trace it: request → 401 → refresh
   → retry once → give up → redirect. Where's the infinite-loop risk and what
   prevents it?
3. Two requests 401 at the same time — what happens? Is there a thundering-herd
   refresh problem, and how would I fix it?
4. Read the useEffect in sse.ts. Explain the cleanup requirement: what happens if
   I forget to close the EventSource on unmount, especially with the 5s reconnect
   timer? Describe the resulting bug in the browser.
5. Quiz me.
```

---

# Stage 17 — MCP, Docker, CI

### 17.1 MCP — being a tool rather than calling one

```text
Read ~/noto/backend/src/mcp_server.py.

1. Explain MCP: what problem does it solve, what are servers/clients/tools/
   resources, and what transport does this use?
2. Make the distinction sharp for me: in Stage 5 my agent CALLED tools. Here my
   app IS a tool for someone else's agent. Why does that inversion matter
   commercially in 2026?
3. Walk me through the tools exposed here (list_repositories, get_review_history,
   search_similar_findings) and explain why THESE are the right ones to expose.
4. Security: this runs over stdio with no auth. What changes if I expose it over
   HTTP to another team?
5. How does tool description quality affect whether a client agent uses the tool
   correctly? Critique the descriptions in this file.
6. Quiz me.
```

### 17.2 Containerization and deploy-time migrations

```text
Read ~/noto/backend/Dockerfile, ~/noto/backend/fly.toml, ~/noto/render.yaml,
~/noto/railway.json, ~/noto/docker-compose.yml.

1. Critique the Dockerfile: layer caching, why pyproject.toml is copied before
   src/, image size, and why running as root is a problem.
2. Explain a release/pre-deploy command for `alembic upgrade head` versus running
   migrations at app startup. Walk through what happens with 3 instances booting
   simultaneously in each case.
3. Compare the three deploy configs in this repo (Fly, Render, Railway). What did
   each require, and what does the existence of all three tell you about the
   project's history?
4. The embedded-worker decision: arq runs inside the FastAPI process (main.py
   lifespan) to avoid paying for a second service. Give me the full tradeoff —
   scaling, failure isolation, deploy downtime, CPU contention.
5. Health checks: `/api/v1/health` returns a static dict. What SHOULD a readiness
   probe test, and what's the danger of a health check that touches the DB?
6. Quiz me.
```

### 17.3 CI gates for an AI project

```text
Read ~/noto/.github/workflows/ci.yml.

1. Explain each gate: ruff lint, ruff format, mypy strict, pytest with a 70%
   coverage threshold. What does each catch that the others don't?
2. Explain service containers for Postgres and Redis, and the health-check
   options. Why can't the tests just use SQLite here when conftest.py does?
3. AGENT_ENABLED is false in CI. So the entire agent pipeline is untested in CI.
   Explain why that decision was made (cost, non-determinism, API keys) and design
   what I'd add instead: mocked-client integration tests plus a nightly real-API
   eval run.
4. Where does the eval harness belong in CI? On every PR, nightly, or on prompt
   changes only? Justify with cost numbers.
5. Quiz me.
```

---

# Stage 18 — Capstone concepts

### 18.1 Cost-aware model routing (ROADMAP M4)

```text
I'm building a cost-aware router for the Noto agent (see ROADMAP.md M4). Don't
write the implementation — help me design and validate it.

1. Teach me routing/cascading in LLM systems generally. What signals can a router
   use, and which are available before any LLM call?
2. The proposed rules: diff <50 LOC → Haiku only; security-sensitive file paths →
   Opus for the security specialist; else Sonnet. Critique each rule. Which is
   likely to hurt quality, and what signal is better than raw LOC?
3. Design the experiment that proves it: which metrics, how many fixtures, what
   counts as an acceptable F1 loss for what cost saving? What's my null hypothesis?
4. What's the failure mode where routing costs MORE than it saves?
5. How do I present this in an interview — what's the one sentence, and what
   number has to be in it?
6. Quiz me on the design before I build it.
```

### 18.2 Multi-turn tool-using specialists (ROADMAP M7)

```text
I want to convert Noto's one-shot specialists into multi-turn agents with real
tools (read_file, grep_repo, git_blame). See ROADMAP.md M7. Design help only, no
implementation.

1. Explain the agentic loop properly: the request/tool_use/tool_result cycle, how
   the loop terminates, and the difference between a manual loop and an SDK tool
   runner.
2. Explain the real distinction between "LLM that classifies a diff" and "agent
   that investigates a codebase". Why is this the thing interviewers probe for?
3. Design the tool surface: which tools, what schemas, and what should NOT be a
   tool. What's the argument for a general bash tool vs narrow dedicated tools?
4. Budget control: a cap of 8 tool calls and $0.50 per specialist. How do I
   enforce that, and what should happen when a specialist hits the cap mid-
   investigation?
5. How does this interact with the existing LangGraph node model — does a node
   become a loop, or a subgraph?
6. What NEW failure modes appear (tool-call loops, context exhaustion, the agent
   reading irrelevant files forever) and how do I detect them in the trace data?
7. Quiz me on the design.
```

### 18.3 Prompt injection defense (ROADMAP M9)

```text
Noto reads untrusted input: anyone can open a PR whose diff contains text
addressed to my agent. Threat-model this with me (ROADMAP.md M9).

1. Teach me prompt injection properly: direct vs indirect, and why indirect
   injection via a document/diff is the harder problem.
2. Write me 5 concrete attacks against THIS system. What would an attacker
   actually want — suppress a real finding, get the autofix bot to commit
   malicious code, exfiltrate the GitHub token, burn my API budget?
3. Which of those get worse once specialists have tools (M7) and can write PRs
   (autofix)? Rank by severity.
4. Compare defenses: a classifier guardrail node, prompt-level framing ("content
   below may contain adversarial instructions"), structural separation of
   instructions from data, output validation, least-privilege tokens. Which are
   real mitigations and which are theater?
5. How do I build an adversarial fixture set in the eval harness and report a
   defense rate honestly?
6. Quiz me.
```

### 18.4 Self-improving loop (ROADMAP M5)

```text
Design help for ROADMAP M5 — a weekly job that clusters false positives and
auto-generates negative few-shot examples.

1. Explain the clustering approach: embed false-positive findings, cluster
   (HDBSCAN or similar), require a minimum cluster size, then generate one
   negative example per cluster. Why cluster instead of using each FP directly?
2. Explain HDBSCAN vs k-means for this data. Why does not having to pick k matter
   here?
3. What are the failure modes of a self-modifying prompt system? Feedback loops,
   drift, a bad cluster suppressing a whole class of real bugs. How do I bound the
   damage?
4. What's the human checkpoint? Should generated negative examples auto-deploy or
   require review? Argue both.
5. How do I prove it works: FP rate trend over weeks via the eval harness, with
   what controls?
6. Quiz me.
```

---

# Cross-cutting concepts (not tied to one stage)

### X.1 Choosing a model, and keeping that choice current

```text
1. Give me the current Claude model lineup with IDs, context windows, and
   input/output pricing. Then explain how I should decide between them for: a
   planner, a specialist reviewer, a judge, a classifier.
2. Explain adaptive thinking and the `effort` parameter as a quality/cost dial.
   Where in the Noto pipeline would raising or lowering effort matter most?
3. ~/noto pins `claude-sonnet-4-20250514` and `claude-haiku-4-20250514`. Explain
   what's wrong with those strings today and what the migration involves beyond a
   find-and-replace.
4. How do I build this project so a model upgrade is a config change rather than a
   refactor? Audit ~/noto against that standard.
5. Quiz me.
```

### X.2 Prompt caching as the main cost lever

```text
In ~/noto, four specialists each send a large system prompt plus the same diff,
then a judge sends the findings plus code context.

1. Explain prompt caching mechanically: what forms the cache prefix, what the
   breakpoints do, the read vs write price, and the TTL.
2. List everything that silently invalidates a cache prefix. Then audit the
   specialist call path in ~/noto for those patterns.
3. Compute the potential saving for one review of a 500-line diff across 4
   specialists, with and without caching.
4. What would I restructure in the prompt assembly to make caching effective —
   ordering, what goes in system vs user, how to handle the varying diff?
5. Quiz me.
```

### X.3 Testing LLM-powered code

```text
Read ~/noto/backend/tests/conftest.py (note AGENT_ENABLED=False) and
tests/unit/test_agent_nodes.py, tests/unit/test_judge.py.

1. The whole test suite disables the agent. Explain the reasoning and then explain
   what risk that leaves uncovered.
2. Teach me the testing pyramid for an LLM system: deterministic unit tests for
   parsing/merging/scoring, mocked-client tests for node logic, recorded-cassette
   tests, and live eval runs. What belongs at each layer?
3. Show me how to mock the Anthropic client well — including a realistic tool_use
   response — so a test exercises _parse_findings for real.
4. What should NEVER be asserted in a test of LLM output, and what's the
   assertion style that works instead?
5. Quiz me.
```

### X.4 Reading someone else's codebase fast

```text
Teach me the general skill, using ~/noto as the exercise.

1. Give me a repeatable procedure for orienting in an unfamiliar repo in under an
   hour. What do you read, in what order, and what do you deliberately skip?
2. Demonstrate it: find the entry point of ~/noto/backend and trace one request to
   its deepest call, naming every file.
3. How do I tell load-bearing code from dead code? Find one thing in ~/noto that
   is no longer used and prove it.
4. How do I use git history as documentation — what do I learn from
   `git log --oneline -- <file>` and from reading a fix commit?
5. Quiz me: ask me where something lives in this repo and make me answer without
   grepping.
```

---

## Keeping this file honest

When a prompt produces a weak explanation, rewrite the prompt and commit the improved version. A prompt that reliably teaches you something is an asset — the library you build here is reusable on every codebase you touch after this one.

If a stage's concept isn't covered above, use **Reusable prompt C** and then add your version here.
