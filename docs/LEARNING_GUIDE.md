# BankLens learning guide

## The four ideas to understand first

1. **Narration classification** translates unstructured payment descriptions into income, obligation, cash, expense, and risk signals.
2. **Cash-flow profiling** aggregates transactions by month to estimate identified income, obligations, and surplus.
3. **FOIR** is average identified monthly obligations divided by average identified monthly income.
4. **Agentic review design** means an AI reviewer can plan checks and draft a memo from evidence, while deterministic metrics remain the source of truth.
5. **Explainability** means every label and risk flag can be traced to the exact statement row that produced it.

## Suggested code-reading order

1. `backend/app/services/statement_intelligence/taxonomy.py`
2. `backend/app/services/statement_intelligence/engine.py`
3. `backend/app/routers/intelligence.py`
4. `backend/app/models/statement_analysis.py`
5. `frontend/src/app/cases/[id]/page.js`
6. `backend/tests/test_statement_intelligence.py`
7. `backend/app/services/rabobank_benchmark.py`
7. `backend/app/services/rabobank_benchmark.py`

## Interview walkthrough

1. Upload the six-month sample statement.
2. Open Narration intelligence and show salary, EMI, card, cash, expense, and return classifications.
3. Explain that transfers and loan disbursements are excluded from identified income.
4. Open Cash flow and explain monthly income, obligations, and surplus.
5. Open Risk evidence and follow SIG002 or SIG003 to the exact transactions.
6. Open AI assessment and explain that the LLM summarizes frozen metrics but cannot alter the score.
7. Run Agent review and explain the loop: the agent plans review steps, inspects persisted evidence, drafts a grounded memo, and asks follow-up questions instead of making the credit decision.
8. Open **Real dataset benchmark** and explain the difference between statement evidence and Rabobank network evidence.
8. Open **Real dataset benchmark** and explain the difference between statement evidence and Rabobank network evidence.

## Honest limitations

- The classifier is an explainable rules baseline, not a trained production NLP model.
- Merchant and counterparty extraction is heuristic.
- The project accepts CSV bank statements in its demonstrated path.
- Thresholds are illustrative and require lender validation.
- No credit approval decision is automated.

## Likely interview questions

**Why rules instead of only an LLM?** Rules make common financial signals deterministic, testable, cheap, and auditable. The LLM is restricted to summarization.

**How would you improve classification?** Create an annotated narration dataset, measure precision/recall by category, train a lightweight text classifier, retain rules for high-precision patterns, and route low-confidence cases to review.

**How do you prevent hallucination?** Send only computed metrics and flags to the model, require flag-code references, keep temperature low, and never let generated text change the underlying score.

**What makes the extension agentic?** The agent has a structured review loop: plan checks, inspect evidence, identify gaps, draft a memo, and route uncertain cases to humans. The key point is that the agent uses computed evidence as tools, rather than directly inventing a credit decision.

**How would this scale?** Move ingestion to a queue, process statements asynchronously, version classifiers, store immutable snapshots, cache portfolio aggregates, and monitor category drift and low-confidence rates.
