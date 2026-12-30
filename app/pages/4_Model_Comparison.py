"""
app/pages/4_Model_Comparison.py — Algorithm Dashboard
Neon-forest Gen Z redesign: KPI tiles with neon accents (lime/pink/lavender),
Plotly interactive dark neon charts, precision/recall benchmarks.
"""

import sys
from pathlib import Path

import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.styles import load_css
from app.utils import init_session, render_sidebar, require_auth, get_evaluation_results
from app.components import render_page_title, render_kpi_card, render_sticker

st.set_page_config(page_title="Model Comparison · FlixJournal", page_icon="📊", layout="wide", initial_sidebar_state="expanded")
load_css()
init_session()
render_sidebar()
require_auth()

st.markdown(
    render_page_title("Model Benchmarks", "Side-by-side performance evaluation of the 3 recommendation algorithms."),
    unsafe_allow_html=True,
)

# ── Load results ───────────────────────────────────────────────────────────────
raw_results = get_evaluation_results()

if raw_results is None:
    st.markdown(
        '<div class="mrs-card" style="text-align:center;padding:52px 24px;margin-top:24px;">'
        '<div style="font-size:2.8rem;margin-bottom:12px;">📊</div>'
        '<div style="font-family:var(--font-display);font-size:1.4rem;font-weight:700;color:var(--text);margin-bottom:6px;">No evaluation data found</div>'
        '<div style="font-size:0.9rem;color:var(--text-muted);">Run <code style="background:rgba(182,255,59,0.1);color:var(--lime);padding:2px 8px;border-radius:6px;font-family:var(--font-mono);">python -m src.evaluate</code> to generate model benchmark metrics.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.stop()

results = raw_results.copy()
results.columns = [c.strip() for c in results.columns]
for c in list(results.columns):
    if c.lower() == "model":
        results = results.rename(columns={c: "model"})
    elif c.lower() == "rmse":
        results = results.rename(columns={c: "RMSE"})
    elif c.lower() == "mae":
        results = results.rename(columns={c: "MAE"})

_MODEL_META: dict[str, tuple[str, str]] = {
    "SVD":     ("SVD (Matrix Factorisation)", "#b6ff3b"),  # Neon Lime
    "Hybrid":  ("Hybrid (CF + Content)",      "#38bdf8"),  # Electric Cyan/Sky
    "User":    ("User-Based CF",              "#a78bfa"),  # Lavender
    "Item":    ("Item-Based CF",              "#ff5ca8"),  # Hot Pink
    "Content": ("Content-Based",              "#fbbf24"),  # Amber
}

def _meta(name: str) -> tuple[str, str]:
    for k, v in _MODEL_META.items():
        if k.lower() in name.lower() or name.lower() in k.lower():
            return v
    return (name, "#34f5a5")

# ── RMSE / MAE KPI tiles ──────────────────────────────────────────────────────
if all(c in results.columns for c in ["model","RMSE","MAE"]):
    st.markdown(
        '<p style="font-family:var(--font-mono);font-size:0.75rem;font-weight:700;letter-spacing:0.14em;'
        'text-transform:uppercase;color:var(--lime);margin-bottom:12px;">Rating Prediction Accuracy (Lower is Better)</p>',
        unsafe_allow_html=True,
    )
    rmae_df = results.drop_duplicates("model")
    kpi_cols = st.columns(len(rmae_df) * 2)
    for i, (_, row) in enumerate(rmae_df.iterrows()):
        m_name = row.get("model", row.get("Model", "Unknown"))
        label, color = _meta(str(m_name))
        with kpi_cols[i * 2]:
            st.markdown(render_kpi_card("RMSE", f"{row['RMSE']:.4f}", sub=label, accent=color), unsafe_allow_html=True)
        with kpi_cols[i * 2 + 1]:
            st.markdown(render_kpi_card("MAE", f"{row['MAE']:.4f}", sub=label, accent=color), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Charts ─────────────────────────────────────────────────────────────────────
try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    BG       = "rgba(0,0,0,0)"
    PLOT_BG  = "rgba(10,20,15,0.7)"
    GRID     = "rgba(182,255,59,0.08)"
    FONT_COL = "#9fb3a6"

    def _base(title_text: str) -> dict:
        return dict(
            title=dict(
                text=title_text,
                font=dict(family="Bricolage Grotesque, sans-serif", size=16, color="#f3f7f2"),
            ),
            paper_bgcolor=BG,
            plot_bgcolor=PLOT_BG,
            font=dict(family="Inter, sans-serif", color=FONT_COL),
            margin=dict(l=40, r=20, t=50, b=40),
            xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, tickfont=dict(family="Space Mono", size=11)),
            yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, tickfont=dict(family="Space Mono", size=11)),
            legend=dict(
                bgcolor="rgba(8,16,12,0.8)",
                bordercolor="rgba(182,255,59,0.2)",
                borderwidth=1,
                font=dict(family="Space Mono", size=11, color="#f3f7f2"),
            ),
            hoverlabel=dict(
                bgcolor="#060d0a",
                font_size=12,
                bordercolor="var(--lime)",
                font_family="Space Mono",
            ),
        )

    tab1, tab2, tab3 = st.tabs(["RMSE & MAE Comparison", "Precision & Recall @ K", "Complete Metrics Table"])

    with tab1:
        if all(c in results.columns for c in ["model","RMSE","MAE"]):
            df_rm = results.drop_duplicates("model")
            labels = [_meta(m)[0] for m in df_rm["model"]]
            colors = [_meta(m)[1] for m in df_rm["model"]]
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name="RMSE", x=labels, y=df_rm["RMSE"].tolist(),
                marker_color=colors, opacity=0.9,
                text=[f"{v:.4f}" for v in df_rm["RMSE"]], textposition="auto",
                textfont=dict(color="#060d0a", family="Space Mono", size=12),
            ))
            fig.add_trace(go.Bar(
                name="MAE", x=labels, y=df_rm["MAE"].tolist(),
                marker_color=colors, opacity=0.45,
                text=[f"{v:.4f}" for v in df_rm["MAE"]], textposition="auto",
                textfont=dict(color="#f3f7f2", family="Space Mono", size=11),
            ))
            fig.update_layout(**_base("RMSE & MAE by Model (Lower is Better)"), barmode="group")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("RMSE/MAE columns not found in results.csv")

    with tab2:
        prec_cols = [c for c in results.columns if c.lower().startswith("precision")]
        rec_cols  = [c for c in results.columns if c.lower().startswith("recall")]
        if prec_cols or rec_cols:
            fig2 = make_subplots(rows=1, cols=2, subplot_titles=["Precision @ K", "Recall @ K"], horizontal_spacing=0.12)
            for _, row in results.iterrows():
                m_name = row.get("model", row.get("Model", "Unknown"))
                label, color = _meta(str(m_name))
                for pc in prec_cols:
                    k = pc.split("@")[-1] if "@" in pc else pc
                    fig2.add_trace(go.Bar(name=f"{label} @{k}", x=[f"K={k}"], y=[row[pc]], marker_color=color, showlegend=True), row=1, col=1)
                for rc in rec_cols:
                    k = rc.split("@")[-1] if "@" in rc else rc
                    fig2.add_trace(go.Bar(name=f"{label} @{k}", x=[f"K={k}"], y=[row[rc]], marker_color=color, showlegend=False, opacity=0.75), row=1, col=2)
            fig2.update_layout(
                paper_bgcolor=BG, plot_bgcolor=PLOT_BG,
                font=dict(family="Inter", color=FONT_COL),
                margin=dict(l=40, r=20, t=60, b=40),
                legend=dict(bgcolor="rgba(8,16,12,0.8)", bordercolor="rgba(182,255,59,0.2)", borderwidth=1),
                hoverlabel=dict(bgcolor="#060d0a"),
                title=dict(text="Top-N Ranking Quality (Higher is Better)", font=dict(family="Bricolage Grotesque", size=16, color="#f3f7f2")),
            )
            fig2.update_xaxes(gridcolor=GRID)
            fig2.update_yaxes(gridcolor=GRID)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            num_cols = [c for c in results.columns if c != "model" and pd.api.types.is_numeric_dtype(results[c])]
            if num_cols:
                fig_gen = go.Figure()
                for c in num_cols:
                    fig_gen.add_trace(go.Bar(name=c, x=results["model"].tolist(), y=results[c].tolist()))
                fig_gen.update_layout(**_base("Model Metrics"), barmode="group")
                st.plotly_chart(fig_gen, use_container_width=True)

    with tab3:
        st.dataframe(
            results,
            use_container_width=True,
            hide_index=True,
        )

except ImportError:
    st.info("Install Plotly (`pip install plotly`) to view visual comparison charts.")
    st.dataframe(results, use_container_width=True)
