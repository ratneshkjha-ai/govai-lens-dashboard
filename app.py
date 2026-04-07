import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(
    page_title="GovAI Lens",
    page_icon="📊",
    layout="wide"
)

# =========================
# CONFIG
# =========================
GOOGLE_SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/1UdIeWatqSKXbvr8l0Tnyu0wU6wmZuMLoyHztqcnLcHw/export?format=csv&gid=0"

# =========================
# CUSTOM STYLING
# =========================
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        font-weight: 800;
        color: #111827;
        margin-bottom: 0.1rem;
    }
    .sub-title {
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 1.6rem;
    }
    .summary-strip {
        background: linear-gradient(90deg, #eff6ff 0%, #f8fafc 100%);
        border: 1px solid #dbeafe;
        border-radius: 16px;
        padding: 1rem 1.2rem;
        margin-bottom: 1.5rem;
        color: #1e3a8a;
        font-size: 1rem;
    }
    .metric-card {
        background: #ffffff;
        padding: 1rem 1.2rem;
        border-radius: 16px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.05);
        border: 1px solid #eef2f7;
        min-height: 120px;
    }
    .metric-label {
        color: #6b7280;
        font-size: 0.95rem;
        margin-bottom: 0.55rem;
        font-weight: 500;
    }
    .metric-value {
        font-size: 1.65rem;
        font-weight: 800;
        color: #111827;
        line-height: 1.2;
        word-break: break-word;
    }
    .metric-sub {
        margin-top: 0.45rem;
        font-size: 0.9rem;
        color: #6b7280;
    }
    .risk-low {
        color: #15803d;
        font-weight: 800;
    }
    .risk-medium {
        color: #d97706;
        font-weight: 800;
    }
    .risk-high {
        color: #dc2626;
        font-weight: 800;
    }
    .risk-critical {
        color: #991b1b;
        font-weight: 800;
    }
    .trend-up {
        color: #dc2626;
        font-weight: 800;
    }
    .trend-down {
        color: #15803d;
        font-weight: 800;
    }
    .trend-stable {
        color: #2563eb;
        font-weight: 800;
    }
    .section-header {
        font-size: 1.9rem;
        font-weight: 800;
        color: #111827;
        margin-top: 1.8rem;
        margin-bottom: 0.9rem;
    }
    .panel-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #111827;
        margin-bottom: 0.7rem;
    }
    .info-box {
        background: #eff6ff;
        border-left: 6px solid #2563eb;
        padding: 1rem;
        border-radius: 12px;
        color: #1e3a8a;
        min-height: 108px;
    }
    .success-box {
        background: #ecfdf5;
        border-left: 6px solid #16a34a;
        padding: 1rem;
        border-radius: 12px;
        color: #166534;
        min-height: 108px;
    }
    .warning-box {
        background: #fffbeb;
        border-left: 6px solid #d97706;
        padding: 1rem;
        border-radius: 12px;
        color: #92400e;
        min-height: 108px;
    }
    .timestamp-box {
        background: #f9fafb;
        border-left: 6px solid #6b7280;
        padding: 1rem;
        border-radius: 12px;
        color: #374151;
        min-height: 108px;
    }
</style>
""", unsafe_allow_html=True)

# =========================
# HELPERS
# =========================
@st.cache_data(ttl=60)
def load_data(url: str) -> pd.DataFrame:
    df = pd.read_csv(url)
    df.columns = [c.strip() for c in df.columns]

    expected = [
        "project_id", "week_id", "risk_score", "risk_level",
        "trend_direction", "top_risk", "recommendation",
        "trend_summary", "timestamp"
    ]
    for col in expected:
        if col not in df.columns:
            df[col] = ""

    df["week_id"] = df["week_id"].astype(str)

    # Normalize week format like W16_2026_Notes_Project-A.txt -> W16_2026
    df["week_id_clean"] = (
        df["week_id"]
        .str.split("_")
        .str[:2]
        .str.join("_")
    )

    df["week_num"] = (
        df["week_id_clean"]
        .str.extract(r"W(\d+)", expand=False)
        .fillna("0")
        .astype(int)
    )

    df["year_num"] = (
        df["week_id_clean"]
        .str.extract(r"_(\d{4})", expand=False)
        .fillna("0")
        .astype(int)
    )

    df["risk_score"] = pd.to_numeric(df["risk_score"], errors="coerce").fillna(0)
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce")

    df = df.sort_values(["project_id", "year_num", "week_num", "timestamp_dt"])
    return df


def risk_class(level: str) -> str:
    level = str(level).upper()
    if level == "LOW":
        return "risk-low"
    if level == "MEDIUM":
        return "risk-medium"
    if level == "HIGH":
        return "risk-high"
    if level == "CRITICAL":
        return "risk-critical"
    return ""


def trend_class(direction: str) -> str:
    direction = str(direction).upper()
    if direction == "INCREASING":
        return "trend-up"
    if direction == "DECREASING":
        return "trend-down"
    return "trend-stable"


def trend_symbol(direction: str) -> str:
    direction = str(direction).upper()
    if direction == "INCREASING":
        return "↑"
    if direction == "DECREASING":
        return "↓"
    return "→"


# =========================
# LOAD DATA
# =========================
df = load_data(GOOGLE_SHEET_CSV_URL)

if df.empty:
    st.error("No data found in the Google Sheet.")
    st.stop()

# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.markdown("## GovAI Lens")
    st.caption("Executive Controls")
    projects = sorted(df["project_id"].dropna().unique().tolist())
    selected_project = st.selectbox("Select Project", projects)

project_df = df[df["project_id"] == selected_project].copy()

if project_df.empty:
    st.error("No records found for selected project.")
    st.stop()

latest = project_df.sort_values("timestamp_dt").iloc[-1]

# Aggregate one score per week
trend_df = (
    project_df.groupby(["week_id_clean", "year_num", "week_num"], as_index=False)
    .agg({"risk_score": "max", "timestamp_dt": "max"})
    .sort_values(["year_num", "week_num"])
)

# Previous week delta
if len(trend_df) >= 2:
    current_score = float(trend_df.iloc[-1]["risk_score"])
    previous_score = float(trend_df.iloc[-2]["risk_score"])
    score_delta = current_score - previous_score
else:
    current_score = float(trend_df.iloc[-1]["risk_score"])
    previous_score = 0
    score_delta = 0

delta_symbol = "↑" if score_delta > 0 else "↓" if score_delta < 0 else "→"
delta_text = f"{delta_symbol} {abs(int(score_delta))} vs previous week"

# =========================
# HEADER
# =========================
st.markdown('<div class="main-title">GovAI Lens</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">AI-Powered Project Governance Dashboard</div>', unsafe_allow_html=True)

st.markdown(
    f"""
    <div class="summary-strip">
        <b>Executive Snapshot:</b> {latest["project_id"]} is currently at 
        <b>{int(latest["risk_score"])}</b> risk score with 
        <b>{latest["risk_level"]}</b> severity and a 
        <b>{latest["trend_direction"]}</b> trajectory.
    </div>
    """,
    unsafe_allow_html=True
)

# =========================
# KPI CARDS
# =========================
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Project</div>
        <div class="metric-value">{latest['project_id']}</div>
        <div class="metric-sub">Current selection</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Latest Risk Score</div>
        <div class="metric-value">{int(latest['risk_score'])}</div>
        <div class="metric-sub">{delta_text}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Latest Risk Level</div>
        <div class="metric-value {risk_class(latest['risk_level'])}">{latest['risk_level']}</div>
        <div class="metric-sub">AI-assessed severity</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Trend Direction</div>
        <div class="metric-value {trend_class(latest['trend_direction'])}">
            {trend_symbol(latest['trend_direction'])} {latest['trend_direction']}
        </div>
        <div class="metric-sub">Week-over-week direction</div>
    </div>
    """, unsafe_allow_html=True)

# =========================
# CHART
# =========================
st.markdown('<div class="section-header">Risk Score Trend</div>', unsafe_allow_html=True)

base = alt.Chart(trend_df)

line = base.mark_line(point=True, strokeWidth=4).encode(
    x=alt.X(
        "week_id_clean:N",
        title="Week",
        sort=trend_df["week_id_clean"].tolist(),
        axis=alt.Axis(labelAngle=0)
    ),
    y=alt.Y(
        "risk_score:Q",
        title="Risk Score",
        scale=alt.Scale(domain=[0, 100])
    ),
    tooltip=[
        alt.Tooltip("week_id_clean:N", title="Week"),
        alt.Tooltip("risk_score:Q", title="Risk Score")
    ]
).properties(height=360)

st.altair_chart(line, use_container_width=True)

# =========================
# INSIGHTS
# =========================
st.markdown('<div class="section-header">Latest AI Insight</div>', unsafe_allow_html=True)

c1, c2 = st.columns(2)

with c1:
    st.markdown('<div class="panel-title">Top Risk</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="info-box">{latest["top_risk"]}</div>', unsafe_allow_html=True)

    st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-title">Recommendation / Mitigation</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="success-box">{latest["recommendation"]}</div>', unsafe_allow_html=True)

with c2:
    st.markdown('<div class="panel-title">Trend Summary</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="warning-box">{latest["trend_summary"]}</div>', unsafe_allow_html=True)

    st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-title">Last Updated</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="timestamp-box">{latest["timestamp"]}</div>', unsafe_allow_html=True)

# =========================
# WEEKLY RISK LOG
# =========================
st.markdown('<div class="section-header">Weekly Risk Log</div>', unsafe_allow_html=True)

display_df = project_df.copy()
display_df["week_id"] = display_df["week_id_clean"]

display_cols = [
    "project_id",
    "week_id",
    "risk_score",
    "risk_level",
    "trend_direction",
    "top_risk",
    "recommendation",
    "trend_summary",
    "timestamp"
]

display_df = display_df[display_cols].sort_values("timestamp", ascending=False)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)