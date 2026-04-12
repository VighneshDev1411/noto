from arq.connections import RedisSettings

from src.config import settings
from src.workers.autofix_task import create_autofix_pr
from src.workers.tasks import review_pr


def parse_redis_url(url: str) -> RedisSettings:
    from urllib.parse import urlparse

    parsed = urlparse(url)
    return RedisSettings(
        host=parsed.hostname or "localhost",
        port=parsed.port or 6379,
        database=int(parsed.path.lstrip("/") or "0"),
        password=parsed.password,
    )


class WorkerSettings:
    functions = [review_pr, create_autofix_pr]
    redis_settings = parse_redis_url(settings.REDIS_URL)
    max_jobs = 10
    job_timeout = 300
    max_tries = 3
    health_check_interval = 30
