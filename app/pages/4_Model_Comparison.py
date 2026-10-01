"""
Model Comparison page (app/pages/4_Model_Comparison.py).
Comprehensive evaluation dashboard comparing User-Based CF, Item-Based CF, and SVD
with interactive charts, metric leaderboards, and a live prediction playground.
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd
import altair as alt

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from app.utils import (
    init_session,
    render_sidebar,
    apply_custom_styles,
    render_genre_badges,
    get_evaluation_results,
    get_recommender_service,
    get_cached_movies
)

st.set_page_config(page_title="Model Benchmark · MovieRecSys", page_icon="📊", layout="wide")
init_session()
apply_custom_styles()
render_sidebar()

st.title("📊 Collaborative Filtering Benchmark & Analysis")
st.caption("Rigorous offline comparison of User-Based CF, Item-Based CF, and SVD evaluated on the 80/20 test split (19,548 ratings).")

results_df = get_evaluation_results()

if results_df is None or results_df.empty:
    st.error("No evaluation results found in `data/results.csv`. Run `python -m src.evaluate` to generate benchmark metrics.")
else:
    # Top Leaderboard Podium
    best_rmse_row = results_df.loc[results_df["RMSE"].idxmin()]
    best_p5_row = results_df.loc[results_df["Precision@5"].idxmax()]
    best_r10_row = results_df.loc[results_df["Recall@10"].idxmax()]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            f"""
            <div class="stat-card" style="border-color: rgba(59, 130, 246, 0.4);">
                <div style="font-size: 1.5rem; margin-bottom: 4px;">🥇 Lowest RMSE</div>
                <div class="stat-val" style="color: #60a5fa;">{best_rmse_row['RMSE']:.4f}</div>
                <div class="stat-label">Best: <b>{best_rmse_row['Model']}</b></div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with col2:
        st.markdown(
            f"""
            <div class="stat-card" style="border-color: rgba(234, 179, 8, 0.4);">
                <div style="font-size: 1.5rem; margin-bottom: 4px;">🎯 Highest Precision@5</div>
                <div class="stat-val" style="color: #facc15;">{best_p5_row['Precision@5'] * 100:.1f}%</div>
                <div class="stat-label">Best: <b>{best_p5_row['Model']}</b></div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with col3:
        st.markdown(
            f"""
            <div class="stat-card" style="border-color: rgba(16, 185, 129, 0.4);">
                <div style="font-size: 1.5rem; margin-bottom: 4px;">📈 Highest Recall@10</div>
                <div class="stat-val" style="color: #34d399;">{best_r10_row['Recall@10'] * 100:.1f}%</div>
                <div class="stat-label">Best: <b>{best_r10_row['Model']}</b></div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Detailed Benchmark Data Table
    st.subheader("📋 Complete Benchmark Metrics Table")
    st.caption("Relevance threshold: Actual rating ≥ 4.0 ⭐.")
    
    formatted_table = results_df.copy()
    st.dataframe(
        formatted_table.style.format({
            "RMSE": "{:.4f}",
            "MAE": "{:.4f}",
            "Precision@5": "{:.2%}",
            "Recall@5": "{:.2%}",
            "Precision@10": "{:.2%}",
            "Recall@10": "{:.2%}",
            "Precision@20": "{:.2%}",
            "Recall@20": "{:.2%}"
        }).highlight_min(subset=["RMSE", "MAE"], color="#1e3a8a")
          .highlight_max(subset=["Precision@5", "Recall@5", "Precision@10", "Recall@10", "Precision@20", "Recall@20"], color="#064e3b"),
        use_container_width=True
    )

    st.markdown("---")

    # Visual Charts
    st.subheader("📈 Visual Metric Comparisons")
    chart_c1, chart_c2 = st.columns(2)

    with chart_c1:
        st.markdown("##### 1. Prediction Error (RMSE & MAE) — Lower is Better")
        err_df = pd.melt(results_df, id_vars=["Model"], value_vars=["RMSE", "MAE"], var_name="Metric", value_name="Error")
        
        err_chart = alt.Chart(err_df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("Model:N", title=""),
            y=alt.Y("Error:Q", title="Error (Points on 1-5 scale)"),
            color=alt.Color("Metric:N", scale=alt.Scale(range=["#3b82f6", "#10b981"])),
            xOffset="Metric:N",
            tooltip=["Model", "Metric", alt.Tooltip("Error:Q", format=".4f")]
        ).properties(height=320)
        st.altair_chart(err_chart, use_container_width=True)

    with chart_c2:
        st.markdown("##### 2. Precision-Recall Across List Sizes (K = 5, 10, 20)")
        p_df = pd.melt(results_df, id_vars=["Model"], value_vars=["Precision@5", "Precision@10", "Precision@20"], var_name="K_str", value_name="Score")
        p_df["K"] = p_df["K_str"].apply(lambda x: int(x.split("@")[1]))
        
        p_chart = alt.Chart(p_df).mark_line(point=True, strokeWidth=3).encode(
            x=alt.X("K:O", title="List Size (K)"),
            y=alt.Y("Score:Q", title="Precision@K", axis=alt.Axis(format="%")),
            color=alt.Color("Model:N", scale=alt.Scale(scheme="category10")),
            tooltip=["Model", "K", alt.Tooltip("Score:Q", format=".2%")]
        ).properties(height=320)
        st.altair_chart(p_chart, use_container_width=True)

    st.markdown("---")

    # Live Prediction Playground
    st.subheader("🎮 Interactive Prediction Playground")
    st.caption("Pick any movie from the catalog to see how all three algorithms score it in real time for your active profile!")

    user = st.session_state.get("user")
    active_uid = user["user_id"] if user else 1
    active_uname = user["username"] if user else "user_1 (Demo)"

    all_movies = get_cached_movies()
    top_options = all_movies.head(50)
    
    selected_mid = st.selectbox(
        f"Select a movie to test predictions for **{active_uname}**:",
        options=top_options["movie_id"].tolist(),
        format_func=lambda x: f"{all_movies.loc[all_movies['movie_id'] == x, 'title'].values[0]} ({all_movies.loc[all_movies['movie_id'] == x, 'release_year'].values[0]})"
    )

    if selected_mid:
        movie_row = all_movies[all_movies["movie_id"] == selected_mid].iloc[0]
        service = get_recommender_service()
        
        pred_ub = service.models.get("user_based").predict(active_uid, selected_mid) if "user_based" in service.models else 0.0
        pred_ib = service.models.get("item_based").predict(active_uid, selected_mid) if "item_based" in service.models else 0.0
        pred_svd = service.models.get("svd").predict(active_uid, selected_mid) if "svd" in service.models else 0.0

        st.markdown(
            f"""
            <div class="movie-card" style="margin-top: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: baseline;">
                    <h3 style="margin: 0; color: #f8fafc;">{movie_row['title']}</h3>
                    <span style="color: #94a3b8;">Era: {movie_row['release_year']}</span>
                </div>
                <div style="margin: 6px 0 16px 0;">{render_genre_badges(movie_row['genres'])}</div>
                
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; text-align: center;">
                    <div style="background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.3); border-radius: 10px; padding: 12px;">
                        <span style="font-size: 0.8rem; color: #94a3b8; text-transform: uppercase;">👥 User-Based CF</span>
                        <div style="font-size: 1.6rem; font-weight: 800; color: #60a5fa; margin-top: 4px;">★ {pred_ub:.2f}</div>
                    </div>
                    <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 10px; padding: 12px;">
                        <span style="font-size: 0.8rem; color: #94a3b8; text-transform: uppercase;">🎯 Item-Based CF</span>
                        <div style="font-size: 1.6rem; font-weight: 800; color: #34d399; margin-top: 4px;">★ {pred_ib:.2f}</div>
                    </div>
                    <div style="background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 10px; padding: 12px;">
                        <span style="font-size: 0.8rem; color: #94a3b8; text-transform: uppercase;">🧠 SVD Matrix Factorization</span>
                        <div style="font-size: 1.6rem; font-weight: 800; color: #a78bfa; margin-top: 4px;">★ {pred_svd:.2f}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")

    # Architectural Trade-offs
    st.subheader("💡 Architectural Analysis & Trade-offs")
    st.markdown("""
    | Approach | Underlying Mechanism | Primary Strengths | Primary Weaknesses | Production Recommendation |
    | :--- | :--- | :--- | :--- | :--- |
    | **User-Based CF** | Pearson correlation on mean-centered ratings; Top-$k$ nearest neighbors. | Intuitive; high serendipity; leverages collective wisdom across users. | Compute complexity scales with $O(\|U\|^2)$; sparse neighbor overlap. | Best for medium-sized platforms with high user interaction density. |
    | **Item-Based CF** | Cosine similarity between item vectors across historical users. | Stable item similarity matrix; can be computed offline; fast real-time lookup. | Requires sufficient ratings per item; popular item bias. | Ideal for large platforms where items change less frequently than users. |
    | **SVD Matrix Factorization** | Low-rank matrix decomposition capturing latent dimensions via regularized SGD. | Superior accuracy; robust to sparsity; ultra-fast $O(k)$ inference latency. | Latent factors are hard to explain; requires batch retraining. | **Recommended production default** for personalized user feeds. |
    """)
