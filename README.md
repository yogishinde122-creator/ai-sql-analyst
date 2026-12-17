# AI SQL Analyst: Bank Churn Insights

Can an AI assistant be trusted to write correct SQL for business questions? This project tests that on a real banking dataset and measures the answer.

**Live dashboard:** (https://ai-sql-analyst-4qwv4ru6uwrxw5jt7ksnfd.streamlit.app/)

## What this project does

1. Builds a DuckDB database from the public Kaggle *Bank Customer Churn* dataset (10,000 customers, 3 countries).
2. Analyses churn with SQL (country, age group, activity, balance, card type).
3. Defines a **golden set of 10 business questions** with hand-verified SQL.
4. Gives an AI assistant only the table schema, asks the same 10 questions, and **automatically scores** its SQL by comparing result tables with the golden queries.

## Results

| Test | Score |
|------|-------|
| AI SQL accuracy, attempt v1 | **8/10 (80%)** |

The two misses (Q5, Q9) had correct numbers but a different result shape, because my questions were ambiguous. Scoring is strict, so they count as wrong. v2 uses clearer question wording.

## Key findings from the data

- Overall churn is 20.38% (2,038 of 10,000 customers).
- Germany has the highest churn (32.44%) versus about 16% in France and Spain.
- Inactive members churn at 26.87% versus 14.27% for active members.
- Churn peaks in the 45-59 age group (49.45%).
- 2,034 of 2,044 customers who complained left. This looks like data leakage, so it should not be used to predict churn.

These are patterns in the data, not proven causes.

## Security and governance layer

AI-written SQL should never run directly on customer data. Every query goes through this path:

```mermaid
flowchart LR
    A[AI or user SQL] --> B[sql_guard: one plain SELECT only]
    B --> C[Role database: viewer / analyst / admin]
    C --> D[Read-only, no file or network access]
    D --> E[Row cap 1000 + 5 s time limit]
    E --> F[Result]
    B --> G[(Audit log)]
    E --> G
```

| Role | What it sees |
|------|--------------|
| viewer | Business columns only. `CustomerId`, `Surname`, `RowNumber` are removed. |
| analyst | Identifiers masked: hashed customer reference, surname initial only. |
| admin | Raw data and the audit log. |

- **Least privilege by construction:** each role gets its own in-memory database built from only the columns it may see. The raw table is dropped before user SQL runs, so SQL cannot reach hidden data.
- **Audit log:** every attempt (allowed, blocked, error, timeout) is stored as one JSON line with time, user, role, question and SQL. Result data is never logged.
- **Tests:** 27 pytest tests (guard, role masking, blocked writes, row cap, timeout, audit), run automatically by GitHub Actions.

Try it in the dashboard's **Secure console** tab: pick a role in the sidebar and run the example queries, including the blocked ones.

## Tech stack

Python, DuckDB, SQL, Pandas, Plotly, Streamlit, pytest, GitHub Actions.

## Project structure

```
app.py                 Streamlit dashboard (reads summary/*.csv)
build_db.py            builds the DuckDB database from the CSV
build_summary.py       exports summary tables for the dashboard
golden_set.py          10 questions with verified SQL and scoring
sql_guard.py           allows only one plain SELECT statement
secure_access.py       role-based data, limits and audit log
secure_console.py      Streamlit "Secure console" tab
tests/                 pytest suite (guard + access layer)
ai_answers_v1.sql      SQL written by the AI for the 10 questions
results_v1.txt         first accuracy test result
summary/               aggregated CSVs used by the dashboard
insights.md            written findings
```

## Run locally

```
pip install -r requirements.txt
streamlit run app.py
```

## Limitations

- The AI step was done manually in a chat window; only the scoring is automated.
- 10 questions is a small test set.
- The dashboard's summary tabs show aggregated numbers only.
- The role selector in the Secure console is a demo. A real deployment would take the role from a login (SSO) instead of a dropdown.
- The audit log is a local file. On Streamlit Community Cloud it is not permanent; a real system would write it to a database.
- Secure console results come from the public dataset, so it contains no real customer data.

## Next steps

- Re-run the test (v2) with clarified questions for Q5 and Q9.
- Add harder questions (joins, window functions).

Built by Yogesh Shinde.