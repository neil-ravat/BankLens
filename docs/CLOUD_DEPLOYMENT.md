# Cloud deployment guide

BankLens is containerized so the same application can move from local Docker Compose to a managed cloud setup. This guide is intentionally vendor-neutral first, then maps the pieces to common cloud services.

## Cloud architecture

```text
Browser
  -> frontend container
  -> backend API container
  -> managed PostgreSQL
  -> object storage for uploaded statements
  -> secrets manager for API keys and JWT secret
  -> logs and metrics
```

## Recommended learning path

1. Run the full stack locally with `docker compose up --build`.
2. Move PostgreSQL to a managed database while keeping frontend/backend local.
3. Deploy the backend container to a managed container service.
4. Deploy the frontend container or host it as a web app.
5. Replace local uploads with object storage.
6. Add logs, health checks, secret rotation, and backups.

## AWS mapping

- Backend: ECS Fargate or App Runner
- Frontend: Amplify Hosting, ECS Fargate, or S3 + CloudFront if exported statically later
- Database: Amazon RDS for PostgreSQL
- Statement files: S3
- Secrets: AWS Secrets Manager or SSM Parameter Store
- Logs: CloudWatch Logs

## GCP mapping

- Backend: Cloud Run
- Frontend: Cloud Run or Firebase Hosting if exported statically later
- Database: Cloud SQL for PostgreSQL
- Statement files: Cloud Storage
- Secrets: Secret Manager
- Logs: Cloud Logging

## Production environment variables

Backend:

```bash
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:5432/DB
SECRET_KEY=<long-random-secret>
ALLOWED_ORIGINS=https://your-frontend-domain
GEMINI_API_KEY=<optional>
GEMINI_MODEL=gemini-2.5-flash
```

Frontend:

```bash
NEXT_PUBLIC_API_URL=https://your-backend-domain
```

## Readiness checklist

- Use synthetic or anonymized demo statements only.
- Keep uploads out of the container filesystem in production.
- Turn off debug mode.
- Use HTTPS-only frontend and backend URLs.
- Store secrets in a managed secret service.
- Enable database backups and point-in-time recovery.
- Add retention policy for uploaded statements and generated review snapshots.
- Capture logs for ingestion failures, analysis runs, and agent-review runs.
