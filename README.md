# Autonomous Code Review Agent

A production-grade SaaS that automatically reviews GitHub pull requests using a multi-agent LangGraph pipeline backed by Claude. Findings are confidence-scored, learned from developer feedback, and can be auto-fixed via AI-generated PRs.

---

## Architecture

```
GitHub Webhook
      │
      ▼
┌─────────────┐    arq job     ┌────────────────────────────────────────────┐
│  FastAPI     │ ──────────────▶│              LangGraph Agent                │
│  (webhook,  │                │                                            │
│   REST API) │                │  ┌──────────┐    ┌──────────────────────┐  │
└─────────────┘                │  │ Planner  │───▶│  Parallel Specialists │  │
                               │  └──────────┘    │  • Security          │  │
┌─────────────┐                │                  │  • Bug               │  │
│  PostgreSQL  │                │                  │  • Performance       │  │
│  + pgvector │◀───────────────│                  │  • Style             │  │
└─────────────┘                │                  └──────────┬───────────┘  │
                               │                             │               │
┌─────────────┐                │                  ┌──────────▼───────────┐  │
│   Redis      │                │                  │     Synthesizer       │  │
│  (arq queue)│                │                  └──────────┬───────────┘  │
└─────────────┘                │                             │               │
                               │                  ┌──────────▼───────────┐  │
┌─────────────┐                │                  │  Confidence Judge     │  │
│  Next.js     │                │                  │  (filters low conf.) │  │
│  Dashboard  │                │                  └──────────┬───────────┘  │
└─────────────┘                └─────────────────────────────┼──────────────┘
                                                             │
                                                    GitHub Review API
```

## Key Features

| Feature | Description |
|---|---|
| **Multi-agent pipeline** | Parallel specialist agents (security, bug, performance, style) run concurrently via LangGraph, then findings are merged by a synthesizer |
| **Confidence judge** | A Claude Haiku judge scores every finding 0–100 and filters below-threshold noise before posting to GitHub |
| **Feedback learning** | Developer replies to review comments (accept / false positive / fixed) are recorded and injected as few-shot examples for the next review on the same repo |
| **Agentic auto-fix PRs** | For findings with `suggestion` blocks, the agent creates a branch, applies all suggestions bottom-to-top, and opens a fix PR |
| **RAG knowledge base** | pgvector stores past review patterns; relevant context is retrieved via cosine similarity and injected into specialist prompts |
| **Real-time SSE** | Dashboard streams review progress via Server-Sent Events |
| **Eval framework** | `scripts/eval_agent.py` benchmarks the agent against synthetic diffs with known expected findings, reporting precision, recall, F1, and per-category accuracy |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 async, Alembic |
| Agent | LangGraph, Anthropic Claude API (`claude-sonnet-4`) |
| Queue | arq (async Redis worker) |
| Database | PostgreSQL 16 + pgvector |
| Frontend | Next.js 14, TypeScript, Recharts |
| Auth | Email/password (passlib + bcrypt) + JWT + guest login |
| Infra | Docker Compose (local), Render + Neon + Upstash (prod) |

---

## Local Setup

**Prerequisites:** Docker, Python 3.12, Node.js 20

```bash
# 1. Clone and configure
git clone https://github.com/your-org/noto.git
cd noto
cp backend/.env.example backend/.env   # fill in ANTHROPIC_API_KEY, GITHUB_TOKEN

# 2. Start everything with one command
chmod +x start.sh && ./start.sh
```

The script starts PostgreSQL + Redis in Docker, runs Alembic migrations, installs deps, and launches the API, worker, and Next.js dev server.

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Dashboard | http://localhost:3000 |

### Seed demo data

```bash
cd backend
python scripts/seed.py
# Login: demo@noto.dev / Demo1234!
```

### Run eval framework

```bash
cd backend
python scripts/eval_agent.py
# With a specific model and JSON output:
python scripts/eval_agent.py --model claude-haiku-4-20250514 --output eval_results.json
```

---

## Running Tests

```bash
cd backend
pip install -e ".[dev]"
pytest --cov=src --cov-report=term-missing
```

CI runs automatically on every push via GitHub Actions (`.github/workflows/ci.yml`):
- `ruff` lint + format check
- `mypy` strict type checking
- `pytest` with 70% coverage threshold

---

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `ANTHROPIC_API_KEY` | Claude API key |
| `GITHUB_TOKEN` | GitHub PAT (for posting reviews + creating PRs) |
| `GITHUB_WEBHOOK_SECRET` | Shared secret for webhook HMAC validation |
| `VOYAGE_API_KEY` | Voyage AI key for embeddings (RAG) |
| `JWT_SECRET_KEY` | 64-char random secret for JWT signing |
| `AGENT_JUDGE_ENABLED` | Enable/disable confidence judge (default: `true`) |
| `AGENT_JUDGE_THRESHOLD` | Minimum confidence score to keep a finding (default: `40`) |

---

## Agent Pipeline — Detailed Flow

```
1. GitHub sends PR webhook → FastAPI validates HMAC signature
2. ReviewJob created → arq task enqueued
3. Worker fetches PR diff via GitHub API
4. RAG: relevant past patterns retrieved from pgvector
5. Feedback: few-shot examples injected from developer-accepted findings
6. Planner decides which specialist domains to activate
7. Specialists run in parallel (async LangGraph fan-out)
8. Synthesizer deduplicates and merges findings
9. Confidence Judge (Claude Haiku) scores each finding 0–100
   - Findings below threshold are filtered (not posted)
10. Approved findings posted as GitHub review comments
11. Developer replies → webhook → feedback stored in DB
12. Next review on same repo benefits from updated few-shot examples
```

---

## Deployment (Free Tier)

| Platform | Service |
|---|---|
| **Neon** | PostgreSQL (serverless, free tier) |
| **Upstash** | Redis (serverless, free tier) |
| **Render** | API + Worker (render.yaml Blueprint) |
| **Vercel** | Next.js frontend |

See `render.yaml` for the Render Blueprint configuration.

---

## Project Structure

```
noto/
├── backend/
│   ├── src/
│   │   ├── api/v1/          # FastAPI routers (auth, repos, reviews, metrics, webhooks)
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── agent/       # LangGraph pipeline (graph, nodes, state, prompts)
│   │   │   ├── autofix.py   # Agentic auto-fix PR service
│   │   │   ├── feedback_examples.py  # Few-shot learning from feedback
│   │   │   ├── github.py    # GitHub API client
│   │   │   └── reviewer.py  # Orchestrates review job lifecycle
│   │   └── workers/         # arq worker tasks
│   ├── alembic/             # Database migrations
│   ├── scripts/
│   │   ├── seed.py          # Demo data seeder
│   │   └── eval_agent.py    # Agent accuracy evaluation framework
│   └── tests/               # pytest unit + integration tests
├── frontend/
│   ├── src/app/             # Next.js App Router pages
│   └── src/components/      # React components
├── .github/workflows/ci.yml # GitHub Actions CI
├── render.yaml              # Render deployment blueprint
├── docker-compose.yml       # Local development infrastructure
└── start.sh                 # One-command local startup
```
