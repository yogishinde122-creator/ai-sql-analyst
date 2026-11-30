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

## Tech stack

Python, DuckDB, SQL, Pandas, Plotly, Streamlit.

## Project structure

```
app.py                 Streamlit dashboard (reads summary/*.csv)
build_db.py            builds the DuckDB database from the CSV
build_summary.py       exports summary tables for the dashboard
golden_set.py          10 questions with verified SQL and scoring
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
- The dashboard shows summary numbers only, not customer-level data.

## Next steps

- Re-run the test (v2) with clarified questions for Q5 and Q9.
- Automate the AI call through an API.
- Add harder questions (joins, window functions).

Built by Yogesh Shinde.