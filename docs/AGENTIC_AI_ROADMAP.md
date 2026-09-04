# Agentic AI roadmap

BankLens extends explainable statement analytics into an agentic credit-risk review workspace. The application produces normalized transactions, narration labels, cash-flow metrics, risk flags, grounded summaries, and agent review snapshots. The agentic layer operates only on those auditable outputs.

## Implemented workflow

1. **Plan the review**
   - Read case context, statement coverage, and available analysis snapshots.
   - Decide which checks are required: income quality, obligation load, repayment behavior, cash dependency, unexplained credits, unusual activity, and missing data.

2. **Inspect evidence**
   - Query persisted transaction signals and risk flags.
   - Attach each finding to stable signal codes and source transaction IDs.
   - Mark low-confidence narrations for analyst review.

3. **Draft the memo**
   - Generate a credit-risk memo with sections for executive view, key concerns, evidence table, and follow-up questions.
   - Use deterministic fallback text if the LLM provider is unavailable or the output fails validation.

4. **Route exceptions**
   - Create analyst follow-up questions when evidence is incomplete.
   - Separate factual findings from judgment calls.
   - Keep final underwriting decisions outside the AI workflow.

## Next implementation steps

- Add richer tool-style checks for volatility, recurring counterparties, salary gaps, and round-number cash patterns.
- Add an analyst correction queue that feeds back into low-confidence narration handling.
- Add memo export for PDF or DOCX review packs.
- Add cloud object storage for uploaded statements.
- Add audit events for each agent run.

## Interview-safe explanation

The agentic design makes analyst review more systematic. The deterministic engine computes the metrics and flags; the AI agent plans the review, inspects evidence, writes a memo, and identifies follow-up questions. It remains decision support, not automated credit approval.
