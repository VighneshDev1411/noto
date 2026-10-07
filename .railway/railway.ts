import { defineRailway, github, preserve, project, redis, service } from "railway/iac";

const REPO = "VighneshDev1411/noto";

export default defineRailway(() => {
  const cache = redis("Redis");

  const api = service("api", {
    source: github(REPO, { branch: "main", rootDirectory: "/backend" }),
    build: {
      builder: "DOCKERFILE",
      dockerfilePath: "Dockerfile",
      watchPatterns: ["/backend/**"],
    },
    deploy: {
      preDeployCommand: ["python -m alembic upgrade head"],
      healthcheckPath: "/api/v1/health",
      healthcheckTimeout: 60,
      restartPolicyMaxRetries: 3,
    },
    env: {
      AGENT_ENABLED: preserve(),
      ANTHROPIC_API_KEY: preserve(),
      DATABASE_URL: preserve(),
      ENVIRONMENT: preserve(),
      FRONTEND_URL: preserve(),
      GITHUB_TOKEN: preserve(),
      GITHUB_WEBHOOK_SECRET: preserve(),
      JWT_SECRET_KEY: preserve(),
      LOG_LEVEL: preserve(),
      PORT: preserve(),
      REDIS_URL: cache.env.REDIS_URL,
      VOYAGE_API_KEY: preserve(),
      WEBHOOK_BASE_URL: preserve(),
    },
  });

  const web = service("web", {
    source: github(REPO, { branch: "main", rootDirectory: "/frontend" }),
    build: {
      builder: "RAILPACK",
      buildCommand: "npm run build",
      watchPatterns: ["/frontend/**"],
    },
    deploy: {
      startCommand: "npm run start",
      healthcheckPath: "/",
      healthcheckTimeout: 60,
      restartPolicyMaxRetries: 3,
    },
    env: {
      NEXT_PUBLIC_API_URL: preserve(),
    },
  });

  return project("noto", {
    resources: [cache, api, web],
  });
});
