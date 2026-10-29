"""Standalone MCP server exposing the Code Review Agent knowledge base.

Run with:
    python -m src.mcp_server

Register with Claude Desktop / Claude Code:
    claude mcp add code-review-agent --transport stdio -- python -m src.mcp_server
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server
from sqlalchemy import select, text

from src.config import settings
from src.database import async_session_factory
from src.models.agent_knowledge import AgentKnowledge
from src.models.repository import Repository
from src.models.review import Review, ReviewComment

app: Server = Server("code-review-agent")


@app.list_tools()  # type: ignore[untyped-decorator,no-untyped-call]
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="list_repositories",
            description="List all active repositories being monitored by the code review agent.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        types.Tool(
            name="get_review_history",
            description="Get the review history for a repository, including summaries and cost metrics.",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "GitHub repository owner"},
                    "repo": {"type": "string", "description": "GitHub repository name"},
                    "limit": {"type": "integer", "description": "Maximum number of reviews to return (default 10)"},
                },
                "required": ["owner", "repo"],
            },
        ),
        types.Tool(
            name="get_review_details",
            description="Get the full findings list for a specific review by its ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "review_id": {"type": "string", "description": "UUID of the review"},
                },
                "required": ["review_id"],
            },
        ),
        types.Tool(
            name="get_suppressed_patterns",
            description="Get patterns that developers have dismissed or marked as false positives for a repository.",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "GitHub repository owner"},
                    "repo": {"type": "string", "description": "GitHub repository name"},
                },
                "required": ["owner", "repo"],
            },
        ),
        types.Tool(
            name="search_similar_findings",
            description="Semantic search over past review findings using a natural language query.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Natural language description of the issue to search for"},
                    "owner": {"type": "string", "description": "GitHub repository owner (optional filter)"},
                    "repo": {"type": "string", "description": "GitHub repository name (optional filter)"},
                    "limit": {"type": "integer", "description": "Maximum results (default 5)"},
                },
                "required": ["query"],
            },
        ),
    ]


@app.call_tool()  # type: ignore[untyped-decorator]
async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    async with async_session_factory() as db:
        if name == "list_repositories":
            result = await db.execute(select(Repository).where(Repository.is_active.is_(True)))
            repos = result.scalars().all()
            data = [{"owner": r.github_owner, "repo": r.github_repo, "id": str(r.id)} for r in repos]
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        if name == "get_review_history":
            owner = arguments["owner"]
            repo = arguments["repo"]
            limit = int(arguments.get("limit", 10))

            repo_result = await db.execute(
                select(Repository).where(Repository.github_owner == owner, Repository.github_repo == repo)
            )
            repository = repo_result.scalar_one_or_none()
            if repository is None:
                return [types.TextContent(type="text", text=json.dumps({"error": "Repository not found"}))]

            reviews_result = await db.execute(
                select(Review).where(Review.repository_id == repository.id).order_by(Review.created_at.desc()).limit(limit)
            )
            reviews = reviews_result.scalars().all()
            data_reviews: list[dict[str, object]] = [
                {
                    "id": str(r.id),
                    "pr_number": r.pr_number,
                    "status": r.status,
                    "summary": (r.summary or "")[:300],
                    "cost_usd": float(r.cost_usd) if r.cost_usd else None,
                    "input_tokens": r.input_tokens,
                    "output_tokens": r.output_tokens,
                    "head_sha": r.head_sha,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in reviews
            ]
            return [types.TextContent(type="text", text=json.dumps(data_reviews, indent=2))]

        if name == "get_review_details":
            review_id = arguments["review_id"]
            review_result = await db.execute(select(Review).where(Review.id == review_id))
            review = review_result.scalar_one_or_none()
            if review is None:
                return [types.TextContent(type="text", text=json.dumps({"error": "Review not found"}))]

            comments_result = await db.execute(select(ReviewComment).where(ReviewComment.review_id == review.id))
            comments = comments_result.scalars().all()
            data_detail: dict[str, object] = {
                "review_id": str(review.id),
                "pr_number": review.pr_number,
                "summary": review.summary,
                "findings": [
                    {
                        "file_path": c.file_path,
                        "line_number": c.line_number,
                        "severity": c.severity,
                        "category": c.category,
                        "body": c.body,
                    }
                    for c in comments
                ],
            }
            return [types.TextContent(type="text", text=json.dumps(data_detail, indent=2))]

        if name == "get_suppressed_patterns":
            owner = arguments["owner"]
            repo = arguments["repo"]

            repo_result = await db.execute(
                select(Repository).where(Repository.github_owner == owner, Repository.github_repo == repo)
            )
            repository = repo_result.scalar_one_or_none()
            if repository is None:
                return [types.TextContent(type="text", text=json.dumps({"error": "Repository not found"}))]

            patterns_result = await db.execute(
                select(AgentKnowledge)
                .where(AgentKnowledge.repository_id == repository.id, AgentKnowledge.suppressed.is_(True))
                .limit(50)
            )
            patterns = patterns_result.scalars().all()
            data = [{"domain": p.domain, "severity": p.severity, "pattern": p.pattern_text[:300]} for p in patterns]
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        if name == "search_similar_findings":
            query = arguments["query"]
            owner = arguments.get("owner")
            repo = arguments.get("repo")
            limit = int(arguments.get("limit", 5))

            try:
                import voyageai

                voyage_client = voyageai.AsyncClient(api_key=settings.VOYAGE_API_KEY)  # type: ignore[attr-defined]
                embed_result = await voyage_client.embed([query], model=settings.VOYAGE_MODEL, input_type="query")
                embedding = list(map(float, embed_result.embeddings[0]))
                vec_str = "[" + ",".join(str(v) for v in embedding) + "]"

                repo_filter = ""
                params: dict[str, Any] = {"vec": vec_str, "k": limit}
                if owner and repo:
                    repo_result2 = await db.execute(
                        select(Repository).where(Repository.github_owner == owner, Repository.github_repo == repo)
                    )
                    repository2 = repo_result2.scalar_one_or_none()
                    if repository2:
                        repo_filter = "AND repository_id = :repo_id"
                        params["repo_id"] = str(repository2.id)

                stmt = text(
                    f"""
                    SELECT domain, severity, pattern_text,
                           1 - (embedding <=> :vec::vector) AS similarity
                    FROM agent_knowledge
                    WHERE suppressed = FALSE
                    {repo_filter}
                    ORDER BY embedding <=> :vec::vector
                    LIMIT :k
                    """
                )
                rows_result = await db.execute(stmt, params)
                rows = rows_result.fetchall()
                data2 = [
                    {"domain": r[0], "severity": r[1], "pattern": r[2][:300], "similarity": round(float(r[3]), 4)} for r in rows
                ]
                return [types.TextContent(type="text", text=json.dumps(data2, indent=2))]
            except Exception as e:
                return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]

        return [types.TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def main() -> None:
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
