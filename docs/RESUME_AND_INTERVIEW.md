# Resume wording

## Project title

**BankLens — Explainable Transaction Narration & Credit-Risk Intelligence**

## Resume bullets

- Built a FastAPI and Next.js bank-statement analytics platform that converts unstructured transaction narrations into explainable income, obligation, repayment, cash, expense, and risk signals.
- Engineered monthly cash-flow features including income stability, fixed-obligation-to-income ratio, repayment discipline, cash dependency, and surplus; linked every risk flag to source transactions.
- Added versioned signal persistence, transparent risk scoring, a grounded Gemini summary with deterministic fallback, PostgreSQL storage, Docker deployment, and automated API/domain tests.

## Thirty-second explanation

BankLens helps an underwriting analyst understand a customer's financial behavior from bank statements. It classifies noisy transaction narrations, separates real income from transfers or loan proceeds, detects EMIs and repayment failures, computes monthly stability and obligation metrics, and produces an explainable risk profile. Every signal is linked to the original transaction, and Gemini only summarizes computed evidence rather than deciding the score.

## Claims to avoid

Do not describe the project as a production credit score, an approved underwriting model, a fraud-proof system, or a fully trained NLP model. Do not claim Tableau AI, PySpark, Java, AutoML, or live bank integrations unless those are later implemented.
