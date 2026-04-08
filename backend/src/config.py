from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://agent:agent_dev@localhost:5432/code_review_agent"
    REDIS_URL: str = "redis://localhost:6379"

    GITHUB_WEBHOOK_SECRET: str = ""
    GITHUB_TOKEN: str = ""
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


settings = Settings()
