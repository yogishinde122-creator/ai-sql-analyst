import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AI SQL Analyst: Bank Churn Insights", page_icon="🏦", layout="wide")

YELLOW = "#FFC107"
NAVY = "#1F2A5A"
GREY = "#9AA3B5"

st.markdown(
    """
<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg,#1F2A5A 0%,#3B4FBF 100%);
       padding: 26px 30px; border-radius: 16px; color: #fff; margin-bottom: 18px;}
.hero h1 {margin: 0; font-size: 2rem; color: #fff;}
.hero p {margin: 6px 0 0; color: #dfe4ff; font-size: 0.95rem;}
.kpi {background: #fff; border: 1px solid #E6E9F2; border-radius: 14px;
      padding: 16px 18px; box-shadow: 0 2px 8px rgba(31,42,90,.06);}
.kpi .label {color: #6B7280; font-size: 0.8rem; text-transform: uppercase; letter-spacing: .04em;}
.kpi .value {font-size: 1.9rem; font-weight: 700; color: #1F2A5A;}
.insight {background: #FFF8E1; border-left: 5px solid #FFC107; padding: 12px 16px;
          border-radius: 8px; margin-bottom: 10px; color: #3a3a3a;}
.footer {text-align: center; color: #9AA3B5; font-size: 0.8rem; margin-top: 30px;}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load():
    return (
        pd.read_csv("summary/overview.csv"),
        pd.read_csv("summary/churn_by_country.csv"),
        pd.read_csv("summary/churn_by_age_group.csv"),
        pd.read_csv("summary/churn_by_activity.csv"),
        pd.read_csv("summary/balance_by_country_exit.csv"),
    )


overview, by_country, by_age, by_activity, bal = load()

st.markdown(
    """
<div class="hero">
  <h1>🏦 AI SQL Analyst: Bank Churn Insights</h1>
  <p>SQL analysis + AI SQL accuracy test on 10,000 customers &nbsp;|&nbsp;
  Built by Yogesh Shinde &nbsp;|&nbsp; Python · DuckDB · SQL · Streamlit</p>
</div>
""",
    unsafe_allow_html=True,
)


def kpi(col, label, value):
    col.markdown(
        f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div></div>',
        unsafe_allow_html=True,
    )


customers = int(overview["customers"].iloc[0])
churned = int(overview["churned"].iloc[0])
churn_pct = overview["churn_pct"].iloc[0]

k1, k2, k3, k4 = st.columns(4)
kpi(k1, "Customers", f"{customers:,}")
kpi(k2, "Left the bank", f"{churned:,}")
kpi(k3, "Overall churn", f"{churn_pct}%")
kpi(k4, "AI SQL accuracy (v1)", "80%")

st.write("")
tab1, tab2, tab3 = st.tabs(["📊 Churn drivers", "💰 Balance analysis", "🤖 AI SQL accuracy test"])


def style(fig, title, ytitle):
    fig.update_layout(
        title=title,
        yaxis_title=ytitle,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=50, b=10),
        title_font=dict(size=16, color=NAVY),
        showlegend=False,
    )
    fig.update_yaxes(gridcolor="#EEF0F6")
    return fig


with tab1:
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(by_country, x="Geography", y="churn_pct", text="churn_pct",
                     color_discrete_sequence=[YELLOW])
        fig.update_traces(textposition="outside")
        st.plotly_chart(style(fig, "Churn by country", "Churn rate (%)"), use_container_width=True)
    with c2:
        order = ["under 30", "30-44", "45-59", "60+"]
        a = by_age.copy()
        a["age_group"] = pd.Categorical(a["age_group"], categories=order, ordered=True)
        a = a.sort_values("age_group")
        fig = px.bar(a, x="age_group", y="churn_pct", text="churn_pct",
                     color_discrete_sequence=[NAVY])
        fig.update_traces(textposition="outside")
        st.plotly_chart(style(fig, "Churn by age group", "Churn rate (%)"), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        act = by_activity.copy()
        act["Member"] = act["IsActiveMember"].map({0: "Inactive", 1: "Active"})
        fig = px.bar(act, x="Member", y="churn_pct", text="churn_pct",
                     color_discrete_sequence=[YELLOW])
        fig.update_traces(textposition="outside")
        st.plotly_chart(style(fig, "Active vs inactive members", "Churn rate (%)"), use_container_width=True)
    with c4:
        st.subheader("Key insights")
        st.markdown('<div class="insight">Germany has the highest churn rate (32.44%).</div>', unsafe_allow_html=True)
        st.markdown('<div class="insight">Inactive members churn at 26.87% vs 14.27% for active members.</div>', unsafe_allow_html=True)
        st.markdown('<div class="insight">2,034 of 2,044 customers who complained left. This looks like data leakage, so it should not be used to predict churn.</div>', unsafe_allow_html=True)
        st.caption("These are averages and patterns, not proven causes.")

with tab2:
    b = bal.copy()
    b["Status"] = b["Exited"].map({0: "Stayed", 1: "Left"})
    fig = px.bar(b, x="Geography", y="avg_balance", color="Status", barmode="group",
                 color_discrete_map={"Stayed": NAVY, "Left": YELLOW})
    fig.update_layout(title="Average balance: customers who left vs stayed",
                      yaxis_title="Average balance", plot_bgcolor="white",
                      title_font=dict(size=16, color=NAVY))
    fig.update_yaxes(gridcolor="#EEF0F6")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('<div class="insight">In France and Spain, customers who left held about 18-22% higher average balances. In Germany the gap is under 1%, so balance alone does not explain its churn.</div>', unsafe_allow_html=True)

with tab3:
    st.write(
        "I wrote 10 business questions with SQL I verified by hand. An AI assistant, given only "
        "the table schema, wrote SQL for the same questions. A script ran both and compared the result tables."
    )
    QUESTIONS = [
        (1, "How many customers are there in total?", True),
        (2, "How many customers have exited?", True),
        (3, "What is the average credit score?", True),
        (4, "How many customers are there in each country?", True),
        (5, "Who are the top 5 customers by balance?", False),
        (6, "What is the average estimated salary by gender?", True),
        (7, "What is the churn rate (%) for each card type?", True),
        (8, "What is the churn rate (%) for active vs inactive members?", True),
        (9, "How many customers complained, and how many of them exited?", False),
        (10, "Among German customers with above-average balance, how many are there and what is their churn rate?", True),
    ]
    table = pd.DataFrame(
        [(q, t, "✅ CORRECT" if ok else "❌ WRONG") for q, t, ok in QUESTIONS],
        columns=["Q", "Question", "Result"],
    )
    correct = sum(1 for _, _, ok in QUESTIONS if ok)
    m1, m2 = st.columns([1, 3])
    m1.metric("First attempt score", f"{correct}/10", f"{correct * 10}%")
    m2.progress(correct / 10)
    st.dataframe(table, hide_index=True, use_container_width=True)
    st.info(
        "The two misses (Q5, Q9): the AI's numbers were right, but the result shape differed from my "
        "golden query because my questions were ambiguous. The scoring is strict, so they count as wrong. "
        "The AI step was done manually in a chat window; only the scoring is automated."
    )

st.markdown('<div class="footer">Built by Yogesh Shinde · Stillaxis · Data: public Kaggle bank churn dataset</div>', unsafe_allow_html=True)