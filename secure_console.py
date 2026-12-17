"""Streamlit tab: run SQL through the role-based, audited access layer."""
import pandas as pd
import streamlit as st

import secure_access as sa

EXAMPLES = {
    "Churn rate by country (safe)": (
        "SELECT Geography, COUNT(*) AS customers,\n"
        "       ROUND(100.0 * SUM(Exited) / COUNT(*), 2) AS churn_pct\n"
        "FROM customers GROUP BY Geography ORDER BY churn_pct DESC"
    ),
    "Top 5 balances (shows identifiers per role)": "SELECT * FROM customers ORDER BY Balance DESC LIMIT 5",
    "Try to read surnames": "SELECT Surname, Balance FROM customers LIMIT 5",
    "Try to delete data (blocked)": "DELETE FROM customers",
    "Try two statements (blocked)": "SELECT 1; DROP TABLE customers",
    "Try to read a server file (blocked)": "SELECT * FROM read_csv_auto('/etc/passwd')",
}

STATUS_ICON = {"ALLOWED": "✅", "BLOCKED": "⛔", "ERROR": "⚠️", "TIMEOUT": "⏱️"}


def render(role_name: str, user: str) -> None:
    role = sa.ROLES[role_name]
    st.markdown('<div class="section-title">Secure query console</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">Every query runs read-only, with a row cap and time limit, '
        "and is written to an audit log. What you can see depends on your role.</div>",
        unsafe_allow_html=True,
    )
    st.info(f"**Role: {role.name}** — {role.description}")

    choice = st.selectbox("Example queries", list(EXAMPLES))
    sql = st.text_area("SQL (table: customers)", EXAMPLES[choice], height=130, key=f"sql_{choice}")
    question = st.text_input("Business question (for the audit log)", "")

    if st.button("Run query", type="primary"):
        result = sa.run_query(sql, role_name, user=user, question=question)
        icon = STATUS_ICON.get(result.status, "")
        if result.status == "ALLOWED":
            st.success(f"{icon} {result.message} in {result.elapsed_ms} ms")
            st.dataframe(pd.DataFrame(result.rows, columns=result.columns), hide_index=True)
        else:
            st.error(f"{icon} {result.status}: {result.message}")

    if role.can_read_audit:
        st.markdown('<div class="section-title">Audit log (admin only)</div>', unsafe_allow_html=True)
        entries = sa.read_audit(role_name, limit=30)
        if entries:
            st.dataframe(
                pd.DataFrame(entries)[["ts", "user", "role", "status", "message", "sql"]],
                hide_index=True,
            )
        else:
            st.caption("No queries logged yet.")
    else:
        st.caption("The audit log is visible to the admin role only.")
