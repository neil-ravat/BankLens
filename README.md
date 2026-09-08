# BankLens

**Agentic AI Credit-Risk Intelligence for Bank Statements**

BankLens helps underwriting and risk analysts turn noisy bank-statement narrations into traceable financial-behavior signals. It identifies income sources, recurring obligations, repayment failures, cash dependency, monthly stability, and unusual activity while keeping every conclusion linked to the source transaction.

BankLens is a decision-support project. It does not approve or reject credit.

## Problem Statement

Bank-statement narrations are inconsistent and difficult to review manually. Analysts need to distinguish real income from transfers or loan proceeds, identify recurring obligations, preserve uncertainty, and trace every finding back to source transactions.

BankLens turns that workflow into a repeatable review path:

```text
CSV statement
    -> validated document
    -> normalized transactions
    -> explainable narration signals
    -> cash-flow and repayment metrics
    -> evidence-backed risk flags
    -> grounded analyst memo and follow-up questions
```

The deterministic analysis engine remains the source of truth. Gemini can improve narrative wording, but it cannot alter transactions, risk scores, or the final human decision boundary.

## Product Workflow

```mermaid
flowchart LR
    A[Create case] --> B[Upload CSV]
    B --> C[Validate document]
    C --> D[Normalize transactions]
    D --> E[Classify narrations]
    E --> F[Calculate metrics]
    F --> G[Persist evidence snapshot]
    G --> H[Generate analyst review]
    H --> I[Human review and correction]
```

## What the platform demonstrates

- CSV bank-statement ingestion and normalized transaction storage
- Explainable narration classification with category, confidence, matched terms, and classifier version
- Salary, business income, rental income, EMI, credit-card, BNPL, cash, expense, and repayment-return detection
- Monthly income stability, fixed-obligation-to-income ratio, repayment discipline, cash dependency, and surplus
- Transparent risk rules with stable codes and transaction-level evidence
- Persisted, versioned statement-analysis snapshots
- Agentic review workflow that plans checks, inspects evidence, drafts a grounded memo, and routes follow-up questions
- Grounded Gemini narrative generation with deterministic offline fallback
- Real-world Rabobank transaction-network benchmark with a reproducible download path
- In-site authenticated Rabobank benchmark view with read-only concentration and anomaly signals
- Object-storage abstraction for uploaded statements with a local provider for development
- Liveness/readiness endpoints and structured request logging for deployment readiness
- Next.js analyst workspace for portfolio, cash flow, narration review, risk evidence, and governance
- FastAPI, PostgreSQL, Docker Compose, and automated tests

## Architecture

```mermaid
flowchart TB
    UI[Next.js analyst workspace]
    API[FastAPI modular monolith]
    DB[(PostgreSQL)]
    STORAGE[Local statement storage]
    GEMINI[Optional Gemini API]
    RABO[Mounted Rabobank graph files]

    UI -->|JWT-authenticated HTTP| API
    API --> DB
    API --> STORAGE
    API --> GEMINI
    API --> RABO
```

The statement-intelligence path and Rabobank path are separate. The first supports case analysis; the second provides descriptive network concentration and anomaly signals. This project is currently a modular monolith, not a microservices, Kubernetes, or serverless deployment.

## Agentic AI review workflow

BankLens includes an agentic AI review workflow for credit-risk analysts. The review agent uses the current transaction evidence, risk flags, and cash-flow metrics as tools rather than making unsupported judgments.

- Create a review plan from the uploaded statement and available case context
- Run structured checks for income quality, obligations, repayment behavior, cash dependency, unexplained credits, and unusual activity
- Produce a grounded credit memo with citations to signal codes and source transactions
- Route low-confidence narrations and missing evidence to analyst review
- Preserve a human-in-the-loop boundary where AI supports the analyst but never approves or rejects credit

This is agentic review orchestration over persisted evidence, not an autonomous approval agent. The current repository does not implement RAG, a vector database, OCR, model fine-tuning, or tool-calling loops.

## Rabobank Network Benchmark

The authenticated `/benchmarks` page analyzes two directed graph files:

| Dataset | Meaning |
|---|---|
| `GN.gpickle` | Transaction frequency |
| `GT.gpickle` | Money transferred |

For both graphs, BankLens calculates inbound and outbound degree, weighted activity, fan-in, fan-out, top-1 and top-10 concentration, average transferred amount, and explainable signals such as `high_fan_in`, `high_weighted_activity`, and `money_frequency_mismatch`.

The API returns at most 25 highest-signal accounts. These are anonymized network signals, not borrower-level credit decisions.

To retrieve the dataset using the repository script:

```bash
./scripts/download_rabobank_dataset.sh
```

The graph files are local demo assets and are mounted read-only into the backend container.

## Processing Flow

```text
Next.js analyst workspace
          |
       FastAPI
          |
  document ingestion -> statement storage -> normalized transactions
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

For the full demonstration, then open `/benchmarks` and switch between transaction frequency and money transferred.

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
| `GET` | `/intelligence/cases/{id}/agent-reviews` | Retrieve review history in newest-first order |
| `GET` | `/intelligence/cases/{id}/feedback` | Retrieve analyst corrections in newest-first order |
| `POST` | `/intelligence/cases/{id}/signals/{signal_id}/feedback` | Record a correction without changing model evidence or risk score |
| `GET` | `/benchmarks/rabobank` | Retrieve real Rabobank graph benchmark metrics |
| `GET` | `/live` | Process liveness check for containers |
| `GET` | `/ready` | Dependency readiness check for database and storage |
| `GET` | `/health` | Compact health summary for local checks |

Interactive API documentation is available at `http://localhost:8000/docs`.

## Verification

```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -q
PYTHONPATH=. .venv/bin/ruff check .

cd ../frontend
npm test
npm run lint
npx next build --webpack

cd ..
docker compose config
git diff --check
```

## Learn and present the project

- Study guide and interview questions: [`docs/LEARNING_GUIDE.md`](docs/LEARNING_GUIDE.md)
- Resume bullets and accurate project explanation: [`docs/RESUME_AND_INTERVIEW.md`](docs/RESUME_AND_INTERVIEW.md)
- Agentic AI implementation notes: [`docs/AGENTIC_AI_ROADMAP.md`](docs/AGENTIC_AI_ROADMAP.md)
- Cloud deployment guide: [`docs/CLOUD_DEPLOYMENT.md`](docs/CLOUD_DEPLOYMENT.md)
- Rabobank benchmark notes: [`demo/datasets/rabobank/README.md`](demo/datasets/rabobank/README.md)
- Signal thresholds are visible in the application's **Signal methodology** page.

## Important limitations

The current narration classifier is an explainable rules baseline. Thresholds are illustrative and require lender validation. Production use would additionally require consent and retention controls, encryption, fairness testing, monitoring, institution-approved scorecards, and support for more statement formats.

Also not currently implemented: production cloud deployment, real S3/GCS provider clients, database migrations, enforced role-based authorization, distributed workers, OCR/PDF ingestion, vector search, and CI/CD. The storage abstraction, environment configuration, health checks, and Docker setup provide a deployment foundation, not a claim of cloud deployment.

## Interview Summary

> BankLens is an explainable bank-statement intelligence platform for underwriting analysts. It normalizes transaction data, classifies narrations with versioned deterministic rules, calculates income, obligation, repayment, and cash-flow indicators, and links every risk flag to source transactions. Its agentic layer plans a review, identifies uncertainty, drafts a grounded memo, and asks follow-up questions while preserving human control over the final decision. I also added a separate Rabobank transaction-network benchmark for concentration and connectivity analysis without mixing graph data into borrower credit analysis.

## Roadmap

- Hybrid rules and TF-IDF/Logistic Regression narration classification
- Labeled evaluation set with precision, recall, F1, and confusion matrices
- CSV/Excel column mapping and ingestion validation reports
- Portfolio-level review queues and analyst workload analytics
- Real S3 or GCS storage adapter behind the current storage interface
- Managed-cloud deployment with database backups, secret rotation, and provider-native observability
