# Agentic AI roadmap

BankLens will evolve from explainable statement analytics into an agentic credit-risk review workspace. The current application already produces normalized transactions, narration labels, cash-flow metrics, risk flags, and grounded summaries. The planned agentic layer should operate only on those auditable outputs.

## Target workflow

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

## Implementation steps

- Add a `review_agent` service that creates a review plan from the latest `StatementAnalysis`.
- Add typed checks for income, obligations, repayment, cash dependency, large credits, and low-confidence narrations.
- Add a `POST /intelligence/cases/{id}/agent-review` endpoint returning plan, findings, memo, and follow-up questions.
- Store review-agent outputs as versioned snapshots.
- Add a frontend tab for agent plan, evidence inspection, memo, and analyst questions.
- Add tests proving that the agent cites existing evidence and cannot alter risk score or risk band.

## Interview-safe explanation

The agentic design is meant to make analyst review more systematic. The deterministic engine computes the metrics and flags; the AI agent plans the review, inspects evidence, writes a memo, and identifies follow-up questions. It remains decision support, not automated credit approval.
