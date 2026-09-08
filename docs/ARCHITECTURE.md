# BankLens architecture

## Product boundary

BankLens converts anonymized bank-statement transactions into explainable behavior signals for underwriting support. It includes an agentic AI review workflow, but it does not make an approval or rejection decision.

## Processing flow

```text
CSV statement
  -> validated document record
  -> storage adapter (local now, S3/GCS adapter planned)
  -> normalized transactions
  -> narration taxonomy (rules-v1)
  -> monthly behavior features
  -> transparent risk rules (statement-v1)
  -> persisted analysis snapshot
  -> deterministic or Gemini-grounded narrative
  -> review-agent checklist, findings, memo, and follow-ups
  -> analyst workspace with transaction evidence
```

The Rabobank benchmark is a separate read-only graph path. It summarizes the
mounted `GN.gpickle` and `GT.gpickle` files for network concentration analysis;
it does not convert graph edges into statement rows or credit decisions.

The graph path preserves direction, calculates inbound and outbound activity,
compares money and transaction-frequency distributions, and flags accounts
above the 99.5th percentile with stable signal codes and explanations.

## Components

- `frontend/`: Next.js analyst workspace for portfolio, case, narration, cash-flow, evidence, and governance views.
- `backend/app/services/storage.py`: storage boundary for uploaded statements. The implemented provider is local disk, shaped like object storage so S3/GCS can be added behind the same interface later.
- `backend/app/routers/intelligence.py`: statement-intelligence API contracts and persistence orchestration.
- `backend/app/services/statement_intelligence/taxonomy.py`: ordered, versioned narration rules.
- `backend/app/services/statement_intelligence/engine.py`: feature engineering, scoring, and evidence construction.
- `backend/app/services/statement_intelligence/summary.py`: constrained GenAI overlay with deterministic fallback.
- `backend/app/services/statement_intelligence/review_agent.py`: agentic review plan, evidence checks, memo, and follow-up generation.
- `backend/app/models/statement_analysis.py`: transaction-level signals and immutable analysis snapshots.
- `backend/app/routers/benchmark.py`: authenticated real-dataset benchmark endpoint.
- `backend/app/services/rabobank_benchmark.py`: read-only graph metrics for the Rabobank files.

## Agentic layer

The agentic layer sits above the deterministic analysis snapshot. It does not classify raw transactions directly or change the risk score. Instead, it treats persisted metrics, signal rows, and risk flags as auditable tools for a structured review.

Agent steps:

1. Build a review plan from case context, statement coverage, and available evidence.
2. Run evidence checks for income quality, obligation load, repayment failures, cash dependency, large unexplained credits, and unusual activity.
3. Create a grounded credit memo with references to stable signal codes and source transactions.
4. Generate analyst follow-up questions when confidence is low or evidence is missing.
5. Record the final review state without replacing human underwriting judgment.

## Explainability

Every narration signal stores its category, subcategory, confidence, matched terms, explanation, classifier version, and source transaction. Every risk flag stores a stable code, score impact, severity, description, and source transactions.

## Risk score

The score is the capped sum of visible rule impacts. Bands are low (0-29), moderate (30-49), high (50-69), and critical (70-100). This is a project methodology, not a regulated lending scorecard.

## Security and governance limits

- Demo data must be synthetic or anonymized.
- Uploaded statements are stored through a storage adapter. Local storage is implemented for development; managed object storage still requires a real cloud adapter before production use.
- LLM prompts receive derived metrics and evidence only.
- The LLM and review agent cannot change metrics, flags, or risk score.
- Human review is required before any credit decision.
- Production deployment would require encryption, access controls, retention policy, consent management, monitoring, fairness testing, and institution-approved thresholds.
