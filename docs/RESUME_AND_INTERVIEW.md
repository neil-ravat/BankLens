# Resume wording

## Project title

**BankLens — Agentic AI Credit-Risk Intelligence**

## Resume bullets

- Built a FastAPI and Next.js bank-statement intelligence platform that converts unstructured transaction narrations into explainable income, obligation, repayment, cash, expense, and risk signals.
- Engineered monthly cash-flow features including income stability, fixed-obligation-to-income ratio, repayment discipline, cash dependency, and surplus; linked every risk flag to source transactions.
- Built an agentic AI review workflow to plan underwriting checks, inspect transaction evidence, draft grounded credit memos, and route low-confidence cases to analyst review.
- Added an authenticated Rabobank transaction-network benchmark with directed concentration and anomaly signals, read-only Docker dataset mounting, and a separate analyst dashboard.

## Thirty-second explanation

BankLens helps an underwriting analyst understand a customer's financial behavior from bank statements. It classifies noisy transaction narrations, separates real income from transfers or loan proceeds, detects EMIs and repayment failures, computes monthly stability and obligation metrics, and produces an explainable risk profile. The agentic layer uses that evidence to plan the review, draft a grounded memo, and surface follow-up questions while keeping the final decision with a human analyst.

## Claims to avoid

Do not describe the project as a production credit score, an approved underwriting model, a fraud-proof system, or a fully trained NLP model. Do not claim Tableau AI, PySpark, Java, AutoML, live bank integrations, or live cloud deployment unless those are later implemented.

## Five-minute demo

1. Open the portfolio and show the case registry.
2. Open a case, upload `demo/sample_bank_statement.csv`, and run analysis.
3. Follow a risk flag to its source transactions and explain the deterministic score.
4. Correct one narration, run the agent review, and show review history plus guardrails.
5. Open **Real dataset benchmark**, switch between money and transaction-frequency views, and explain the concentration and anomaly signals.
