from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=["../.env", ".env"], env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://agent:agent_dev@localhost:5432/code_review_agent"
    REDIS_URL: str = "redis://localhost:6379"

    GITHUB_WEBHOOK_SECRET: str = ""
    GITHUB_TOKEN: str = ""
    WEBHOOK_BASE_URL: str = ""
    ANTHROPIC_API_KEY: str = ""

    JWT_SECRET_KEY: str = "change-this-to-a-random-64-char-string"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "DEBUG"

    MAX_DIFF_SIZE_BYTES: int = 100_000
    MAX_FILES_PER_REVIEW: int = 50

    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    CLAUDE_MAX_TOKENS: int = 4096

    VOYAGE_API_KEY: str = ""
    VOYAGE_MODEL: str = "voyage-code-3"
    VOYAGE_EMBEDDING_DIM: int = 1024

    RESEND_API_KEY: str = ""
    FROM_EMAIL: str = "reviews@yourapp.com"
    NOTIFICATIONS_ENABLED: bool = False

    FRONTEND_URL: str = "http://localhost:3000"

    AGENT_ENABLED: bool = True
    AGENT_RAG_TOP_K: int = 10
    AGENT_RAG_DEDUP_THRESHOLD: float = 0.05
    AGENT_PLANNER_MODEL: str = "claude-haiku-4-20250514"
    AGENT_SPECIALIST_MODEL: str = "claude-sonnet-4-20250514"
    AGENT_SYNTHESIZER_MODEL: str = "claude-sonnet-4-20250514"

    AGENT_JUDGE_ENABLED: bool = True
    AGENT_JUDGE_MODEL: str = "claude-haiku-4-20250514"
    AGENT_JUDGE_THRESHOLD: int = 40


settings = Settings()
