# BankLens

**Agentic AI Credit-Risk Intelligence for Bank Statements**

BankLens helps underwriting and risk analysts turn noisy bank-statement narrations into traceable financial-behavior signals. It identifies income sources, recurring obligations, repayment failures, cash dependency, monthly stability, and unusual activity while keeping every conclusion linked to the source transaction.

BankLens is a decision-support project. It does not approve or reject credit.

## What the platform demonstrates

- CSV bank-statement ingestion and normalized transaction storage
- Explainable narration classification with category, confidence, matched terms, and classifier version
- Salary, business income, rental income, EMI, credit-card, BNPL, cash, expense, and repayment-return detection
- Monthly income stability, fixed-obligation-to-income ratio, repayment discipline, cash dependency, and surplus
- Transparent risk rules with stable codes and transaction-level evidence
- Persisted, versioned statement-analysis snapshots
- Agentic review workflow that plans checks, inspects evidence, drafts a grounded memo, and routes follow-up questions
- Grounded Gemini narrative generation with deterministic offline fallback
- Next.js analyst workspace for portfolio, cash flow, narration review, risk evidence, and governance
- FastAPI, PostgreSQL, Docker Compose, and automated tests

## Agentic AI review workflow

BankLens includes an agentic AI review workflow for credit-risk analysts. The review agent uses the current transaction evidence, risk flags, and cash-flow metrics as tools rather than making unsupported judgments.

- Create a review plan from the uploaded statement and available case context
- Run structured checks for income quality, obligations, repayment behavior, cash dependency, unexplained credits, and unusual activity
- Produce a grounded credit memo with citations to signal codes and source transactions
- Route low-confidence narrations and missing evidence to analyst review
- Preserve a human-in-the-loop boundary where AI supports the analyst but never approves or rejects credit

## Architecture

```text
Next.js analyst workspace
          |
       FastAPI
          |
  document ingestion -> normalized transactions
          |
  narration taxonomy -> behavior features -> risk flags
          |                                  |
  transaction signals              analysis snapshot
          |                                  |
       PostgreSQL        grounded summary / review agent
```

Detailed design: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## Quick start

```bash
cp .env.example .env
cp backend/.env.example backend/.env
docker compose up --build
```

Open `http://localhost:3000`, register an analyst account, create a customer case, upload [`demo/sample_bank_statement.csv`](demo/sample_bank_statement.csv), and analyze the statement.

Local-development instructions: [`START_BANKLENS.md`](START_BANKLENS.md)

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/cases` | Create a customer review case |
| `POST` | `/cases/{id}/documents?file_type=bank_statement` | Upload a statement |
| `POST` | `/financial/cases/{id}/normalise` | Replace normalized rows for uploaded sources |
| `POST` | `/intelligence/cases/{id}/analyze` | Classify narrations and create an analysis snapshot |
| `GET` | `/intelligence/cases/{id}/analysis` | Retrieve the latest profile and risk evidence |
| `GET` | `/intelligence/cases/{id}/signals` | Retrieve transaction-level labels |
| `POST` | `/intelligence/cases/{id}/summary` | Generate a grounded narrative assessment |
| `POST` | `/intelligence/cases/{id}/agent-review` | Run an agentic review over persisted evidence |
| `GET` | `/intelligence/cases/{id}/agent-review` | Retrieve the latest agent review snapshot |

Interactive API documentation is available at `http://localhost:8000/docs`.

## Verification

```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -q

cd ../frontend
npm run lint
npx next build --webpack
```

## Learn and present the project

- Study guide and interview questions: [`docs/LEARNING_GUIDE.md`](docs/LEARNING_GUIDE.md)
- Resume bullets and accurate project explanation: [`docs/RESUME_AND_INTERVIEW.md`](docs/RESUME_AND_INTERVIEW.md)
- Agentic AI implementation notes: [`docs/AGENTIC_AI_ROADMAP.md`](docs/AGENTIC_AI_ROADMAP.md)
- Cloud deployment guide: [`docs/CLOUD_DEPLOYMENT.md`](docs/CLOUD_DEPLOYMENT.md)
- Signal thresholds are visible in the application's **Signal methodology** page.

## Important limitations

The current narration classifier is an explainable rules baseline. Thresholds are illustrative and require lender validation. Production use would additionally require consent and retention controls, encryption, fairness testing, monitoring, institution-approved scorecards, and support for more statement formats.

## Roadmap

- Hybrid rules and TF-IDF/Logistic Regression narration classification
- Labeled evaluation set with precision, recall, F1, and confusion matrices
- CSV/Excel column mapping and ingestion validation reports
- Analyst corrections, low-confidence review queues, and feedback capture
- Managed-cloud deployment with object storage, secrets, database backups, and observability
