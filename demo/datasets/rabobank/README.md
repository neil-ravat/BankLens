# Rabobank Banking Transactions Dataset

This directory documents the real-world transaction benchmark used alongside
BankLens. The source data contains anonymized Rabobank account-to-account
transactions covering 2010 through 2020.

## What the dataset contains

- 1,624,030 anonymized bank accounts
- 4,127,043 account-to-account transaction relationships
- total transferred amount for each account pair
- transaction count for each account pair
- two weighted network views: money transferred and transaction frequency

This is real-world banking data, but it is not a bank-statement export. It does
not provide per-row narrations, statement balances, salary labels, or borrower
repayment outcomes. It is therefore useful for transaction-network and anomaly
experiments, not as a direct replacement for the CSV files uploaded to the
BankLens statement workflow.

## Download

From the repository root, run:

```bash
bash scripts/download_rabobank_dataset.sh
```

The script downloads the source archive into `demo/datasets/rabobank/raw/`.
The raw directory is ignored by Git because the source files are large.

If you downloaded the graph files manually, `GN.gpickle` and `GT.gpickle` may
also be stored directly in this directory. They are ignored by Git for the
same reason. `GN` is the transaction-frequency graph and `GT` is the
money-transferred graph.

The upstream project currently distributes the graph files through this Google
Drive folder:

https://drive.google.com/drive/folders/1D2nHBcCLiuNwN7c-BA6FjbHIHs5b28mH

## License and citation

The upstream repository publishes the dataset under CC0 1.0. Review the source
license before redistributing downloaded files. Please cite:

Saxena, A., Pei, Y., Veldsink, J., van Ipenburg, W., Fletcher, G., and
Pechenizkiy, M. (2021). *The banking transactions dataset and its comparative
analysis with scale-free networks*. IEEE/ACM ASONAM.

Source repository: https://github.com/akratiiet/RaboBank_Dataset

## BankLens use

Use this dataset to demonstrate a separate benchmark pipeline for:

1. account-network exploration;
2. concentration and counterparty analysis;
3. unusual transaction-link detection; and
4. comparison of network-level signals with statement-level evidence.

Keep these files as a separate network-analysis input. The BankLens upload
workflow expects a statement CSV with dates, narrations, credits, debits, and
balances, which the graph files do not contain.

## Run the BankLens benchmark

Install the backend dependencies and summarize both local files:

```bash
cd backend
uv sync
cd ..
backend/.venv/bin/python scripts/rabobank_benchmark.py
```

This reports directed inbound/outbound activity, top-account concentration,
99.5th-percentile fan-in/fan-out outliers, high weighted activity, average
transfer size, and money/frequency mismatches. It is a real-data network
benchmark, not a credit decision or a replacement for statement-level evidence.

Do not convert missing narrations or dates into invented statement fields. Any
future adapter should preserve the source schema and label derived fields as
aggregations.
