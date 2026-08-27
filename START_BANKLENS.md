# Start BankLens locally

## Docker (recommended)

1. Copy `.env.example` to `.env` and `backend/.env.example` to `backend/.env`.
2. Run `docker compose up --build`.
3. Open `http://localhost:3000`.
4. Register an analyst account, create a customer case, and upload `demo/sample_bank_statement.csv`.
5. Select **Analyze statement**.

## Local development

Backend:

```bash
cd backend
PYTHONPATH=. .venv/bin/uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm run dev
```

The Gemini overlay is optional. Without `GEMINI_API_KEY`, the project returns a deterministic grounded assessment so the complete workflow remains demonstrable offline.
