import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import secure_console
import secure_access

st.set_page_config(
    page_title="AI SQL Analyst: Bank Churn Insights",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAVY = "#14204F"
INDIGO = "#3B4FBF"
YELLOW = "#FFC107"
ORANGE = "#FF8A3D"
RED = "#E5484D"
GREEN = "#2FB67C"
MUTED = "#6B7280"
HEAT = [[0, "#FFE08A"], [0.5, "#FFA94D"], [1, "#E5484D"]]

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, p, div, span, label {font-family: 'Inter', sans-serif;}
#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"] {background: transparent;}
.stApp {background: linear-gradient(180deg,#F4F6FF 0%,#FFFFFF 40%,#FFF9EA 100%);}
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1240px;}

/* Hero */
.hero {position: relative; overflow: hidden; border-radius: 22px; padding: 34px 38px; color: #fff;
       background: linear-gradient(120deg,#14204F 0%,#2A3FA8 55%,#4C63D9 100%);
       box-shadow: 0 14px 36px rgba(20,32,79,.28); margin-bottom: 22px;}
.hero:before {content:""; position:absolute; right:-70px; top:-90px; width:300px; height:300px;
       background: radial-gradient(circle,#FFC107 0%,rgba(255,193,7,0) 70%); opacity:.55;}
.hero:after {content:""; position:absolute; right:140px; bottom:-120px; width:260px; height:260px;
       background: radial-gradient(circle,#7C93FF 0%,rgba(124,147,255,0) 70%); opacity:.5;}
.hero .tag {display:inline-block; background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.28);
       padding:4px 14px; border-radius:999px; font-size:.78rem; letter-spacing:.06em; margin-bottom:12px;}
.hero h1 {margin:0; font-size:2.3rem; font-weight:800; color:#fff; letter-spacing:-.02em; position:relative; z-index:1;}
.hero h1 span {color:#FFC107;}
.hero p {margin:10px 0 0; color:#DDE3FF; font-size:1rem; position:relative; z-index:1;}

/* KPI cards */
.kpi {position:relative; background:#fff; border-radius:18px; padding:20px 22px 18px;
      box-shadow: 0 6px 20px rgba(20,32,79,.08); border:1px solid #EEF0F8; overflow:hidden;
      transition: transform .2s ease, box-shadow .2s ease;}
.kpi:hover {transform: translateY(-4px); box-shadow: 0 14px 30px rgba(20,32,79,.14);}
.kpi .bar {position:absolute; left:0; top:0; height:5px; width:100%;}
.kpi .icon {font-size:1.5rem; margin-bottom:6px;}
.kpi .label {color:#6B7280; font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; font-weight:600;}
.kpi .value {font-size:2.1rem; font-weight:800; color:#14204F; line-height:1.15;}
.kpi .sub {color:#9AA3B5; font-size:.78rem; margin-top:2px;}

/* Chart cards */
div[data-testid="stVerticalBlockBorderWrapper"] {background:#fff; border-radius:18px !important;
      border:1px solid #EEF0F8 !important; box-shadow: 0 6px 20px rgba(20,32,79,.06); padding:6px 8px;}

/* Tabs as pills */
.stTabs [data-baseweb="tab-list"] {gap:8px; background:#EEF1FF; padding:6px; border-radius:14px; width:fit-content;}
.stTabs [data-baseweb="tab"] {border-radius:10px; padding:8px 20px; height:auto; font-weight:600; color:#4B5563;}
.stTabs [aria-selected="true"] {background:#14204F !important; color:#fff !important;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}

/* Insight cards */
.insight {display:flex; gap:14px; align-items:flex-start; background:#fff; border-radius:14px;
      padding:14px 16px; margin-bottom:12px; border:1px solid #EEF0F8; border-left:6px solid #FFC107;
      box-shadow: 0 4px 14px rgba(20,32,79,.05);}
.insight.red {border-left-color:#E5484D;}
.insight.green {border-left-color:#2FB67C;}
.insight.blue {border-left-color:#3B4FBF;}
.insight .ic {font-size:1.4rem;}
.insight .tx {color:#2B2F3A; font-size:.93rem; line-height:1.45;}
.insight .tx b {color:#14204F;}

h2, h3 {color:#14204F; font-weight:700;}
.section-title {font-size:1.15rem; font-weight:700; color:#14204F; margin:4px 0 2px;}
.section-sub {color:#6B7280; font-size:.85rem; margin-bottom:6px;}
.chip {display:inline-block; background:#EEF1FF; color:#3B4FBF; border-radius:999px; padding:4px 12px;
      font-size:.78rem; font-weight:600; margin:0 6px 6px 0;}
.footer {text-align:center; color:#9AA3B5; font-size:.8rem; margin-top:34px;}
[data-testid="stSidebar"] {background: linear-gradient(180deg,#14204F 0%,#1F2F73 100%);}
[data-testid="stSidebar"] * {color:#E8ECFF !important;}
[data-testid="stSidebar"] .chip {background:rgba(255,255,255,.14); color:#fff !important;}
[data-testid="stSidebar"] a {color:#FFC107 !important; text-decoration:none; font-weight:600;}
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

customers = int(overview["customers"].iloc[0])
churned = int(overview["churned"].iloc[0])
churn_pct = float(overview["churn_pct"].iloc[0])
stayed = customers - churned

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("## 🏦 About this project")
    st.markdown(
        "A SQL analysis of bank customer churn, plus a test of how accurately "
        "an AI assistant can write SQL for business questions."
    )
    st.markdown("**Tech stack**")
    st.markdown(
        '<span class="chip">Python</span><span class="chip">DuckDB</span>'
        '<span class="chip">SQL</span><span class="chip">Pandas</span>'
        '<span class="chip">Plotly</span><span class="chip">Streamlit</span>',
        unsafe_allow_html=True,
    )
    st.markdown("**Dataset**")
    st.markdown("Public Kaggle bank churn data, 10,000 customers, 3 countries. Only summary numbers are shown here.")
    st.markdown("---")
    st.markdown("**Secure console (demo)**")
    demo_role = st.selectbox("Role", list(secure_access.ROLES), index=0)
    demo_user = st.text_input("User name", "demo-user")
    st.markdown("---")
    st.markdown("**Built by Yogesh Shinde**")
    st.markdown("[GitHub repo](https://github.com/yogishinde122-creator/ai-sql-analyst)")

# ---------------- Hero ----------------
st.markdown(
    """
<div class="hero">
  <div class="tag">SQL ANALYSIS · AI ACCURACY TEST</div>
  <h1>AI SQL Analyst: <span>Bank Churn Insights</span></h1>
  <p>Why do customers leave the bank, and can an AI write the SQL to find out? Explored on 10,000 customers.</p>
</div>
""",
    unsafe_allow_html=True,
)


# ---------------- KPI cards ----------------
def kpi(col, icon, label, value, sub, color):
    col.markdown(
        f"""<div class="kpi"><div class="bar" style="background:{color}"></div>
        <div class="icon">{icon}</div><div class="label">{label}</div>
        <div class="value">{value}</div><div class="sub">{sub}</div></div>""",
        unsafe_allow_html=True,
    )


k1, k2, k3, k4 = st.columns(4)
kpi(k1, "👥", "Customers", f"{customers:,}", "in the dataset", INDIGO)
kpi(k2, "🚪", "Left the bank", f"{churned:,}", f"{stayed:,} stayed", RED)
kpi(k3, "📉", "Overall churn", f"{churn_pct}%", "share of customers lost", ORANGE)
kpi(k4, "🤖", "AI SQL accuracy", "80%", "first attempt, 8 of 10 correct", GREEN)

st.write("")


def base(fig, title=None, ytitle=None, height=360):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=NAVY)) if title else None,
        font=dict(family="Inter, sans-serif", color="#374151"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        height=height,
        showlegend=False,
        coloraxis_showscale=False,
        hoverlabel=dict(bgcolor=NAVY, font_color="white"),
        yaxis_title=ytitle,
    )
    fig.update_yaxes(gridcolor="#EEF0F6", zeroline=False)
    fig.update_xaxes(showgrid=False, title=None)
    return fig


def heat_bar(df, x, y, title, ytitle="Churn rate (%)"):
    fig = px.bar(df, x=x, y=y, color=y, color_continuous_scale=HEAT)
    fig.update_traces(
        texttemplate="%{y:.1f}%",
        textposition="outside",
        marker_line_width=0,
        hovertemplate="%{x}<br>Churn rate: %{y:.2f}%<extra></extra>",
    )
    fig.update_yaxes(range=[0, float(df[y].max()) * 1.2])
    return base(fig, title, ytitle)


def insight(icon, text, kind=""):
    st.markdown(
        f'<div class="insight {kind}"><div class="ic">{icon}</div><div class="tx">{text}</div></div>',
        unsafe_allow_html=True,
    )


CFG = {"displayModeBar": False}

tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Churn drivers", "💰 Balance analysis", "🤖 AI SQL accuracy test", "🔐 Secure console"]
)

# ---------------- Tab 1 ----------------
with tab1:
    left, right = st.columns([1, 1])
    with left:
        with st.container(border=True):
            st.plotly_chart(heat_bar(by_country, "Geography", "churn_pct", "Churn by country"), config=CFG)
    with right:
        with st.container(border=True):
            a = by_age.copy()
            order = ["under 30", "30-44", "45-59", "60+"]
            a["age_group"] = pd.Categorical(a["age_group"], categories=order, ordered=True)
            a = a.sort_values("age_group")
            st.plotly_chart(heat_bar(a, "age_group", "churn_pct", "Churn by age group"), config=CFG)

    left2, right2 = st.columns([1, 1])
    with left2:
        with st.container(border=True):
            act = by_activity.copy()
            act["Member"] = act["IsActiveMember"].map({0: "Inactive", 1: "Active"})
            st.plotly_chart(heat_bar(act, "Member", "churn_pct", "Active vs inactive members"), config=CFG)
    with right2:
        with st.container(border=True):
            donut = go.Figure(
                go.Pie(
                    labels=["Stayed", "Left"],
                    values=[stayed, churned],
                    hole=0.68,
                    marker=dict(colors=[INDIGO, YELLOW], line=dict(color="#fff", width=3)),
                    textinfo="none",
                    hovertemplate="%{label}: %{value:,} customers (%{percent})<extra></extra>",
                )
            )
            donut.add_annotation(
                text=f"<b>{churn_pct}%</b><br><span style='font-size:12px;color:#6B7280'>churned</span>",
                showarrow=False,
                font=dict(size=28, color=NAVY),
            )
            donut = base(donut, "Stayed vs left")
            donut.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.05, x=0.25))
            st.plotly_chart(donut, config=CFG)

    st.markdown('<div class="section-title">Key insights</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        insight("🌍", "<b>Germany</b> has the highest churn rate at <b>32.44%</b>, about double France and Spain.", "red")
        insight("😴", "<b>Inactive members</b> churn at <b>26.87%</b> versus <b>14.27%</b> for active members.", "")
    with c2:
        insight("🎂", "Churn peaks in the <b>45-59</b> age group at <b>49.45%</b>.", "blue")
        insight(
            "⚠️",
            "<b>2,034 of 2,044</b> customers who complained left. This looks like <b>data leakage</b> "
            "(the complaint is probably recorded at or after exit), so it should not be used to predict churn.",
            "green",
        )
    st.caption("These are averages and patterns, not proven causes.")

# ---------------- Tab 2 ----------------
with tab2:
    countries = sorted(bal["Geography"].unique().tolist())
    chosen = st.multiselect("Filter countries", countries, default=countries)
    b = bal[bal["Geography"].isin(chosen)].copy()
    b["Status"] = b["Exited"].map({0: "Stayed", 1: "Left"})
    if b.empty:
        st.info("Select at least one country.")
    else:
        with st.container(border=True):
            fig = px.bar(
                b, x="Geography", y="avg_balance", color="Status", barmode="group",
                color_discrete_map={"Stayed": INDIGO, "Left": YELLOW},
            )
            fig.update_traces(
                texttemplate="%{y:,.0f}",
                textposition="outside",
                hovertemplate="%{x} (%{fullData.name})<br>Average balance: %{y:,.0f}<extra></extra>",
            )
            fig = base(fig, "Average balance: customers who left vs stayed", "Average balance", height=420)
            fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.12, x=0.55, title=None))
            st.plotly_chart(fig, config=CFG)
    insight(
        "💡",
        "In <b>France and Spain</b>, customers who left held about <b>18-22% higher</b> average balances. "
        "In <b>Germany</b> the gap is under 1%, so balance alone does not explain its churn.",
        "blue",
    )

# ---------------- Tab 3 ----------------
with tab3:
    st.markdown('<div class="section-title">Can an AI write correct SQL?</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">I wrote 10 business questions with SQL I verified by hand. An AI assistant, '
        "given only the table schema, wrote SQL for the same questions. A script ran both and compared the result tables.</div>",
        unsafe_allow_html=True,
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
    correct = sum(1 for _, _, ok in QUESTIONS if ok)
    wrong = len(QUESTIONS) - correct

    g1, g2 = st.columns([1, 2])
    with g1:
        with st.container(border=True):
            gauge = go.Figure(
                go.Pie(
                    labels=["Correct", "Wrong"],
                    values=[correct, wrong],
                    hole=0.7,
                    marker=dict(colors=[GREEN, RED], line=dict(color="#fff", width=3)),
                    textinfo="none",
                    sort=False,
                    hovertemplate="%{label}: %{value} questions<extra></extra>",
                )
            )
            gauge.add_annotation(
                text=f"<b>{correct}/10</b><br><span style='font-size:12px;color:#6B7280'>{correct * 10}% accuracy</span>",
                showarrow=False,
                font=dict(size=28, color=NAVY),
            )
            gauge = base(gauge, "First attempt score", height=330)
            gauge.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.05, x=0.25))
            st.plotly_chart(gauge, config=CFG)
    with g2:
        with st.container(border=True):
            table = pd.DataFrame(
                [(q, t, "✅ Correct" if ok else "❌ Wrong") for q, t, ok in QUESTIONS],
                columns=["Q", "Question", "Result"],
            )
            st.dataframe(table, hide_index=True, height=380)

    insight(
        "🔎",
        "<b>The two misses (Q5, Q9):</b> the AI's numbers were right, but the result shape differed from my golden "
        "query because my questions were ambiguous. The scoring is strict, so they count as wrong. "
        "Clearer wording is the fix for the next test.",
        "",
    )
    st.caption("The AI step was done manually in a chat window; only the scoring is automated.")

# ---------------- Tab 4 ----------------
with tab4:
    secure_console.render(demo_role, demo_user)

st.markdown(
    '<div class="footer">Built by Yogesh Shinde · Stillaxis · Data: public Kaggle bank churn dataset</div>',
    unsafe_allow_html=True,
)