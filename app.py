"""
Windows System & Network Activity Monitoring MIS
Main Dashboard Application
"""

import streamlit as st
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import threading

from monitor import SystemMonitor
from database import DatabaseManager
from alerts import AlertManager
from reports import ReportGenerator

# ─────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────
st.set_page_config(
    page_title="System Monitoring MIS",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────
st.markdown("""
<style>
    body { font-family: 'Segoe UI', sans-serif; }
    .metric-card {
        background: linear-gradient(135deg, #1e293b, #0f172a);
        border-radius: 12px;
        padding: 20px;
        border: 1px solid #334155;
        text-align: center;
        margin-bottom: 10px;
    }
    .metric-value { font-size: 2.4rem; font-weight: bold; }
    .metric-label { font-size: 0.9rem; color: #94a3b8; margin-top: 4px; }
    .status-ok     { color: #22c55e; }
    .status-warn   { color: #f59e0b; }
    .status-crit   { color: #ef4444; }
    .alert-box {
        background: #450a0a;
        border-left: 4px solid #ef4444;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 6px 0;
        font-size: 0.9rem;
        color: #fca5a5;
    }
    .section-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #cbd5e1;
        border-bottom: 1px solid #334155;
        padding-bottom: 6px;
        margin-bottom: 12px;
    }
    [data-testid="metric-container"] {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 12px;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# Init singletons
# ─────────────────────────────────────────
@st.cache_resource
def get_monitor():
    return SystemMonitor()

@st.cache_resource
def get_db():
    return DatabaseManager()

@st.cache_resource
def get_alert_manager():
    return AlertManager()

@st.cache_resource
def get_reporter():
    return ReportGenerator()

monitor  = get_monitor()
db       = get_db()
alerts   = get_alert_manager()
reporter = get_reporter()

# ─────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🖥️ System Monitor MIS")
    st.markdown("---")
    page = st.radio("Navigation", [
        "📊 Live Dashboard",
        "📈 Historical Trends",
        "🔔 Alerts",
        "📋 Reports",
        "⚙️  Settings",
    ])
    st.markdown("---")

    # Threshold sliders
    st.markdown("### 🎛️ Alert Thresholds")
    cpu_thresh  = st.slider("CPU %",    50, 100, alerts.thresholds["cpu"],    5)
    ram_thresh  = st.slider("RAM %",    50, 100, alerts.thresholds["ram"],    5)
    disk_thresh = st.slider("Disk %",   50, 100, alerts.thresholds["disk"],   5)
    net_thresh  = st.slider("Net MB/s",  1,  50, alerts.thresholds["net_mb"], 1)
    if st.button("Save Thresholds"):
        alerts.set_thresholds(cpu_thresh, ram_thresh, disk_thresh, net_thresh)
        st.success("Thresholds saved!")

    st.markdown("---")
    refresh_rate = st.selectbox("Refresh (sec)", [2, 5, 10, 30], index=1)
    auto_refresh  = st.checkbox("Auto-refresh", value=True)

# ─────────────────────────────────────────
# Collect & log data
# ─────────────────────────────────────────
data = monitor.collect()
db.log(data)
active_alerts = alerts.check(data)

# ─────────────────────────────────────────
# Helper: colour by value
# ─────────────────────────────────────────
def colour(val, warn=70, crit=90):
    if val >= crit:  return "status-crit"
    if val >= warn:  return "status-warn"
    return "status-ok"

def gauge(title, value, suffix="%", max_val=100, warn=70, crit=90):
    clr = "#22c55e" if value < warn else ("#f59e0b" if value < crit else "#ef4444")
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": suffix, "font": {"size": 28}},
        title={"text": title, "font": {"size": 14, "color": "#94a3b8"}},
        gauge={
            "axis": {"range": [0, max_val], "tickcolor": "#475569"},
            "bar":  {"color": clr},
            "bgcolor": "#1e293b",
            "bordercolor": "#334155",
            "steps": [
                {"range": [0,    warn], "color": "#14532d"},
                {"range": [warn, crit], "color": "#713f12"},
                {"range": [crit, max_val], "color": "#450a0a"},
            ],
        }
    ))
    fig.update_layout(
        paper_bgcolor="#0f172a", font_color="#e2e8f0",
        margin=dict(l=20, r=20, t=40, b=10), height=200,
    )
    return fig

def line_chart(df, cols, title, yrange=None):
    fig = go.Figure()
    palette = ["#38bdf8", "#a78bfa", "#34d399", "#fb923c"]
    for i, c in enumerate(cols):
        if c in df.columns:
            fig.add_trace(go.Scatter(
                x=df["timestamp"], y=df[c],
                name=c, mode="lines",
                line=dict(color=palette[i % len(palette)], width=2),
                fill="tozeroy", fillcolor=palette[i % len(palette)].replace(")", ",0.08)").replace("rgb", "rgba"),
            ))
    fig.update_layout(
        title=title,
        paper_bgcolor="#0f172a", plot_bgcolor="#0f172a",
        font_color="#e2e8f0",
        xaxis=dict(showgrid=False, color="#475569"),
        yaxis=dict(showgrid=True, gridcolor="#1e293b", range=yrange),
        legend=dict(bgcolor="#1e293b", bordercolor="#334155"),
        margin=dict(l=10, r=10, t=40, b=10), height=260,
    )
    return fig

# ══════════════════════════════════════════
# PAGE: Live Dashboard
# ══════════════════════════════════════════
if page == "📊 Live Dashboard":
    st.markdown(f"## 📊 Live System Dashboard")
    st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
               f"Host: {data['hostname']} | OS: {data['os']}")

    # Alert banner
    if active_alerts:
        for a in active_alerts:
            st.markdown(f'<div class="alert-box">⚠️ {a}</div>', unsafe_allow_html=True)

    # ── Gauges Row ──────────────────────────
    g1, g2, g3, g4 = st.columns(4)
    g1.plotly_chart(gauge("CPU Usage",  data["cpu_pct"],        "%"), use_container_width=True)
    g2.plotly_chart(gauge("RAM Usage",  data["ram_pct"],        "%"), use_container_width=True)
    g3.plotly_chart(gauge("Disk Usage", data["disk_pct"],       "%"), use_container_width=True)
    g4.plotly_chart(gauge("Net Upload", data["net_upload_mb"], "MB/s", max_val=50, warn=20, crit=40), use_container_width=True)

    # ── KPI Row ────────────────────────────
    st.markdown("---")
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("CPU Cores",        data["cpu_cores"])
    k2.metric("CPU Freq (MHz)",   f"{data['cpu_freq_mhz']:.0f}")
    k3.metric("RAM Total (GB)",   f"{data['ram_total_gb']:.1f}")
    k4.metric("RAM Used (GB)",    f"{data['ram_used_gb']:.1f}")
    k5.metric("Disk Total (GB)",  f"{data['disk_total_gb']:.1f}")
    k6.metric("Disk Free (GB)",   f"{data['disk_free_gb']:.1f}")

    # ── Mini Trends (last 60 rows) ─────────
    st.markdown("---")
    st.markdown('<p class="section-title">📉 Recent Trends (last 60 samples)</p>', unsafe_allow_html=True)
    hist = db.get_recent(60)
    if not hist.empty:
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(line_chart(hist, ["cpu_pct"], "CPU %", [0, 100]), use_container_width=True)
            st.plotly_chart(line_chart(hist, ["disk_pct"], "Disk %", [0, 100]), use_container_width=True)
        with c2:
            st.plotly_chart(line_chart(hist, ["ram_pct"], "RAM %", [0, 100]), use_container_width=True)
            st.plotly_chart(line_chart(hist, ["net_upload_mb", "net_download_mb"], "Network (MB/s)"), use_container_width=True)

    # ── Processes Table ────────────────────
    st.markdown("---")
    st.markdown('<p class="section-title">🔎 Top Processes by CPU</p>', unsafe_allow_html=True)
    procs = monitor.top_processes(10)
    if procs:
        st.dataframe(
            pd.DataFrame(procs),
            use_container_width=True,
            hide_index=True,
        )

    # Auto refresh
    if auto_refresh:
        time.sleep(refresh_rate)
        st.rerun()

# ══════════════════════════════════════════
# PAGE: Historical Trends
# ══════════════════════════════════════════
elif page == "📈 Historical Trends":
    st.markdown("## 📈 Historical Trends")

    col1, col2 = st.columns(2)
    with col1:
        hours = st.selectbox("Time range", [1, 3, 6, 12, 24, 48], index=2)
    with col2:
        metric_choice = st.multiselect(
            "Metrics",
            ["cpu_pct", "ram_pct", "disk_pct", "net_upload_mb", "net_download_mb"],
            default=["cpu_pct", "ram_pct"],
        )

    hist = db.get_last_hours(hours)
    if hist.empty:
        st.info("No historical data yet. Let the dashboard run for a few minutes.")
    else:
        st.plotly_chart(line_chart(hist, metric_choice, f"Last {hours} hour(s)"), use_container_width=True)

        # Stats table
        st.markdown("### 📊 Summary Statistics")
        stats_cols = [c for c in metric_choice if c in hist.columns]
        if stats_cols:
            st.dataframe(hist[stats_cols].describe().round(2), use_container_width=True)

        # Hourly heatmap for CPU
        st.markdown("### 🌡️ CPU Usage Heatmap (by hour)")
        hist["hour"] = pd.to_datetime(hist["timestamp"]).dt.hour
        heat = hist.groupby("hour")["cpu_pct"].mean().reset_index()
        fig_heat = px.bar(heat, x="hour", y="cpu_pct",
                          color="cpu_pct", color_continuous_scale="RdYlGn_r",
                          labels={"hour": "Hour of Day", "cpu_pct": "Avg CPU %"},
                          title="Average CPU Usage by Hour")
        fig_heat.update_layout(paper_bgcolor="#0f172a", plot_bgcolor="#0f172a",
                                font_color="#e2e8f0", margin=dict(t=40), height=280)
        st.plotly_chart(fig_heat, use_container_width=True)

# ══════════════════════════════════════════
# PAGE: Alerts
# ══════════════════════════════════════════
elif page == "🔔 Alerts":
    st.markdown("## 🔔 Alert Center")

    if active_alerts:
        st.error(f"**{len(active_alerts)} active alert(s) right now!**")
        for a in active_alerts:
            st.markdown(f'<div class="alert-box">⚠️ {a}</div>', unsafe_allow_html=True)
    else:
        st.success("✅ All systems operating within normal thresholds.")

    st.markdown("---")
    st.markdown("### 📜 Alert History (last 100)")
    alert_hist = db.get_alerts(100)
    if alert_hist.empty:
        st.info("No alerts recorded yet.")
    else:
        st.dataframe(alert_hist, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("### 📊 Alert Frequency")
    if not alert_hist.empty and "message" in alert_hist.columns:
        counts = alert_hist["message"].value_counts().reset_index()
        counts.columns = ["Alert", "Count"]
        fig_bar = px.bar(counts, x="Alert", y="Count",
                         color="Count", color_continuous_scale="Reds")
        fig_bar.update_layout(paper_bgcolor="#0f172a", plot_bgcolor="#0f172a",
                               font_color="#e2e8f0", height=300)
        st.plotly_chart(fig_bar, use_container_width=True)

# ══════════════════════════════════════════
# PAGE: Reports
# ══════════════════════════════════════════
elif page == "📋 Reports":
    st.markdown("## 📋 Report Generation")

    c1, c2 = st.columns(2)
    with c1:
        report_hours = st.selectbox("Report period", [1, 6, 12, 24, 48, 72], index=3)
    with c2:
        fmt = st.selectbox("Format", ["CSV", "PDF"])

    hist = db.get_last_hours(report_hours)

    if hist.empty:
        st.warning("No data available for the selected period.")
    else:
        st.markdown("### 📊 Preview (first 20 rows)")
        st.dataframe(hist.head(20), use_container_width=True, hide_index=True)

        # Stats
        st.markdown("### 📈 Summary")
        num_cols = ["cpu_pct", "ram_pct", "disk_pct", "net_upload_mb", "net_download_mb"]
        existing = [c for c in num_cols if c in hist.columns]
        st.dataframe(hist[existing].agg(["mean", "max", "min"]).round(2).T,
                     use_container_width=True)

        if fmt == "CSV":
            csv = reporter.to_csv(hist)
            st.download_button(
                "⬇️ Download CSV",
                data=csv,
                file_name=f"mis_report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
            )
        else:
            pdf_bytes = reporter.to_pdf(hist, report_hours)
            st.download_button(
                "⬇️ Download PDF",
                data=pdf_bytes,
                file_name=f"mis_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
            )

# ══════════════════════════════════════════
# PAGE: Settings
# ══════════════════════════════════════════
elif page == "⚙️  Settings":
    st.markdown("## ⚙️ System Information & Settings")

    st.markdown("### 🖥️ System Info")
    sys_info = monitor.system_info()
    info_df = pd.DataFrame(sys_info.items(), columns=["Property", "Value"])
    st.dataframe(info_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("### 🗃️ Database Management")
    col1, col2 = st.columns(2)
    with col1:
        total_rows = db.row_count()
        st.metric("Total logged samples", total_rows)
    with col2:
        if st.button("🗑️ Clear all data (keep last 24h)"):
            db.prune(keep_hours=24)
            st.success("Old data pruned!")

    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.info("""
    **Windows System & Network Activity Monitoring MIS**
    
    - Student: Divyansh Dubey | Reg: 231070001
    - Program: B.Tech T.Y. Computer Engineering
    - Course: Management Information Systems Lab
    - Stack: Python · Streamlit · psutil · SQLite · Plotly
    """)
