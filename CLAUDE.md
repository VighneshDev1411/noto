@AGENTS.md

No comments in the code
Production-grade application targeting SaaS. Not a college project.
Plan first, then execute. Be token-efficient.

## Project: Autonomous Code Review Agent

### Stack
- Backend: Python 3.12 + FastAPI + SQLAlchemy 2.0 async + Alembic
- Job Queue: arq (async Redis)
- Database: PostgreSQL 16 + pgvector
- LLM: Claude API (claude-sonnet-4) via anthropic SDK
- Agent Framework: LangGraph (Phase 2+)
- Frontend: Next.js 14 + TypeScript (Phase 4)
- Deployment: Docker Compose

### Conventions
- No inline comments in code
- Type hints on all function signatures
- Pydantic models for all request/response schemas
- Async everywhere (async def, async sessions, async httpx)
- structlog for all logging (JSON in prod, pretty in dev)
- ruff for linting + formatting, mypy for type checking
- Tests with pytest + pytest-asyncio
