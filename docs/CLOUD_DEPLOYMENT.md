# Cloud deployment guide

BankLens is containerized so the same application can move from local Docker Compose to a managed cloud setup. This guide is intentionally vendor-neutral first, then maps the pieces to common cloud services.

Current implementation status:

- Implemented locally: Docker Compose, PostgreSQL container, backend/frontend containers, local uploaded-statement storage, liveness/readiness endpoints, structured JSON request logs, and file-backed secret settings.
- Not yet implemented: a real S3 or GCS SDK adapter, managed database provisioning, managed secret creation, CI/CD, public hosting, and cloud monitoring dashboards.

Do not describe BankLens as cloud-deployed until those provider resources actually exist.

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
5. Implement the `StatementStorage` provider for S3 or GCS and replace local uploads with managed object storage.
6. Add logs, health checks, secret rotation, and backups.

## AWS mapping

- Backend: ECS Fargate or App Runner
- Frontend: Amplify Hosting, ECS Fargate, or S3 + CloudFront if exported statically later
- Database: Amazon RDS for PostgreSQL
- Statement files: S3
- Secrets: AWS Secrets Manager or SSM Parameter Store
- Logs: CloudWatch Logs

Starter path:

1. Create an S3 bucket with default encryption and public access blocked.
2. Give the backend task role permission for `s3:PutObject`, `s3:GetObject`, and `s3:DeleteObject` on only the BankLens prefix.
3. Add an `S3StatementStorage` implementation behind `backend/app/services/storage.py`.
4. Set `STORAGE_BACKEND=s3`, `OBJECT_STORAGE_BUCKET=<bucket>`, `OBJECT_STORAGE_PREFIX=banklens`, and `AWS_REGION=<region>`.
5. Keep `/ready` failing until the S3 adapter can actually write and read a probe object.

## GCP mapping

- Backend: Cloud Run
- Frontend: Cloud Run or Firebase Hosting if exported statically later
- Database: Cloud SQL for PostgreSQL
- Statement files: Cloud Storage
- Secrets: Secret Manager
- Logs: Cloud Logging

Starter path:

1. Create a Cloud Storage bucket with uniform bucket-level access and default encryption.
2. Give the backend service account object read/write access only to the BankLens bucket or prefix.
3. Add a `GcsStatementStorage` implementation behind `backend/app/services/storage.py`.
4. Set `STORAGE_BACKEND=gcs`, `OBJECT_STORAGE_BUCKET=<bucket>`, `OBJECT_STORAGE_PREFIX=banklens`, and `GCP_PROJECT_ID=<project>`.
5. Keep `/ready` failing until the GCS adapter can actually write and read a probe object.

## Production environment variables

Backend:

```bash
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:5432/DB
ENVIRONMENT=production
SECRET_KEY=<long-random-secret>
SECRET_KEY_FILE=<optional path mounted by container platform>
ALLOWED_ORIGINS=https://your-frontend-domain
STORAGE_BACKEND=local
UPLOADS_DIR=/app/uploads
OBJECT_STORAGE_BUCKET=<set when s3/gcs adapter is implemented>
OBJECT_STORAGE_PREFIX=banklens
LOG_LEVEL=INFO
LOG_FORMAT=json
GEMINI_API_KEY=<optional>
GEMINI_API_KEY_FILE=<optional path mounted by container platform>
GEMINI_MODEL=gemini-2.5-flash
```

Frontend:

```bash
NEXT_PUBLIC_API_URL=https://your-backend-domain
```

## Readiness checklist

- Use synthetic or anonymized demo statements only.
- Keep uploads on a mounted volume for local Docker, and move them to managed object storage before real production use.
- Turn off debug mode.
- Use HTTPS-only frontend and backend URLs.
- Store secrets in a managed secret service.
- Enable database backups and point-in-time recovery.
- Add retention policy for uploaded statements and generated review snapshots.
- Capture logs for ingestion failures, analysis runs, and agent-review runs.

## Operational endpoints

- `GET /live`: process is running. Use for simple container liveness.
- `GET /ready`: database and storage are reachable. Use for traffic readiness.
- `GET /health`: compact local summary for quick checks and demos.

`/ready` is stricter than `/live`. For example, if `STORAGE_BACKEND=s3` is selected before a real S3 adapter exists, liveness can still pass while readiness reports `not_ready`.
