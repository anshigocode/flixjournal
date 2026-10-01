"""
Recommendations page (app/pages/3_Recommendations.py).
Provides Top-N personalized recommendations using User-Based CF, Item-Based CF,
or SVD Matrix Factorization, with Bayesian fallback for cold-start users.
Features rich movie cards, explanation tags, and instant rate-in-place widgets.
"""

import sys
import time
from pathlib import Path
import streamlit as st
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from src.data_prep import GENRE_NAMES
from app.utils import (
    init_session,
    render_sidebar,
    apply_custom_styles,
    render_genre_badges,
    require_auth,
    get_recommender_service
)

st.set_page_config(page_title="Personalized Recommendations · MovieRecSys", page_icon="🎯", layout="wide")
init_session()
apply_custom_styles()
render_sidebar()

user = require_auth()
user_id = user["user_id"]
username = user["username"]

st.title("🎯 Personalized Recommendations")
st.caption(f"Curated recommendations for **{username}** based on collaborative filtering models.")

service = get_recommender_service()

# Model Cards & Settings
with st.container():
    st.markdown("#### ⚙️ Recommendation Configuration")
    col_model, col_n, col_genre = st.columns([1.8, 1.2, 1.2])

    with col_model:
        model_selection = st.selectbox(
            "Select Recommendation Algorithm:",
            options=["SVD (Matrix Factorization)", "Item-Based CF", "User-Based CF"],
            index=0,
            help="Choose between Latent Factor SVD, Item-Item Similarity, or User-User Neighborhood CF."
        )

    with col_n:
        top_n = st.slider("Number of Recommendations:", min_value=5, max_value=30, value=config.DEFAULT_TOP_N, step=5)

    with col_genre:
        all_genres = ["All"] + [g for g in GENRE_NAMES if g != "unknown"]
        genre_filter = st.selectbox("Genre Filter:", all_genres, index=0)

# Model description badge
model_descriptions = {
    "SVD (Matrix Factorization)": "🧠 <b>SVD Matrix Factorization</b>: Decomposes the rating matrix into latent taste factors. Best accuracy, robust against sparsity.",
    "Item-Based CF": "🎯 <b>Item-Based CF</b>: Identifies items with similar rating patterns to movies you previously rated highly.",
    "User-Based CF": "👥 <b>User-Based CF</b>: Finds users whose taste profiles strongly correlate with yours and recommends their favorites."
}
st.markdown(
    f"""
    <div style="background: rgba(30, 41, 59, 0.4); border-left: 4px solid #60a5fa; padding: 10px 14px; border-radius: 0 8px 8px 0; margin-bottom: 20px; font-size: 0.88rem; color: #cbd5e1;">
        {model_descriptions.get(model_selection)}
    </div>
    """,
    unsafe_allow_html=True
)

# Run Inference with Latency Measurement
start_time = time.perf_counter()
recs_df, is_fallback, status_msg = service.get_recommendations(
    user_id=user_id,
    model_name=model_selection,
    n=top_n,
    genre=genre_filter if genre_filter != "All" else None
)
latency_ms = (time.perf_counter() - start_time) * 1000

if is_fallback:
    st.markdown(
        f"""
        <div style="background: linear-gradient(135deg, rgba(234, 179, 8, 0.15), rgba(180, 83, 9, 0.2)); border: 1px solid rgba(234, 179, 8, 0.4); border-radius: 12px; padding: 16px; margin-bottom: 20px;">
            <div style="display: flex; gap: 12px; align-items: center;">
                <span style="font-size: 2rem;">🌟</span>
                <div>
                    <b style="color: #facc15; font-size: 1.05rem;">Cold Start Fallback Mode</b>
                    <p style="margin: 4px 0 0 0; color: #fef08a; font-size: 0.9rem;">
                        {status_msg}
                    </p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
else:
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <div>
                <h3 style="margin: 0; color: #f8fafc;">Top {len(recs_df)} Tailored Recommendations</h3>
                <p style="margin: 0; color: #94a3b8; font-size: 0.85rem;">Generated via <b>{model_selection}</b> &bull; Inference latency: <span style="color: #34d399; font-weight: 600;">{latency_ms:.1f} ms</span></p>
            </div>
            <span class="score-badge" style="background: rgba(59, 130, 246, 0.15); border-color: rgba(59, 130, 246, 0.4); color: #60a5fa;">
                Never Recommended Before ✓
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )

if recs_df.empty:
    st.info("No recommendations found for this genre filter. Try selecting 'All' genres or rating additional movies.")
else:
    for rank, (idx, row) in enumerate(recs_df.iterrows(), 1):
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        pred_rating = float(row["predicted_rating"])

        # Determine reason badge
        if is_fallback:
            reason_badge = '<span class="genre-badge" style="background-color: #f59e0b;">🌟 Bayesian Popular</span>'
        elif "svd" in model_selection.lower():
            reason_badge = '<span class="genre-badge" style="background-color: #8b5cf6;">🧠 Latent Taste Match</span>'
        elif "item" in model_selection.lower():
            reason_badge = '<span class="genre-badge" style="background-color: #10b981;">🎯 Similar to Your Favorites</span>'
        else:
            reason_badge = '<span class="genre-badge" style="background-color: #3b82f6;">👥 Liked by Similar Users</span>'

        with st.container():
            col_rank, col_details, col_pred, col_rate = st.columns([0.8, 5.5, 2.2, 2.5])

            with col_rank:
                st.markdown(
                    f"""
                    <div style="display: flex; height: 100%; align-items: center; justify-content: center; padding-top: 14px;">
                        <span class="rank-pill">#{rank}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with col_details:
                st.markdown(
                    f"""
                    <div style="padding-top: 4px;">
                        <div style="display: flex; align-items: baseline; gap: 8px;">
                            <h4 style="margin: 0; color: #f8fafc; font-size: 1.15rem;">{title}</h4>
                            <span style="color: #94a3b8; font-size: 0.85rem;">({year})</span>
                        </div>
                        <div style="margin: 6px 0 4px 0;">
                            {render_genre_badges(genres)}
                            {reason_badge}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with col_pred:
                st.markdown(
                    f"""
                    <div style="padding-top: 6px; text-align: center;">
                        <span class="score-badge" style="font-size: 1.05rem;">
                            ★ {pred_rating:.2f} <span style="font-size: 0.75rem; color: #a1a1aa; font-weight: normal;">/ 5.0</span>
                        </span>
                        <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 4px;">Predicted Score</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with col_rate:
                st.caption("Seen it? Rate now:")
                c_sel, c_btn = st.columns([1.6, 1])
                with c_sel:
                    rate_val = st.select_slider(
                        f"Rate rec {mid}",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        value=4.0,
                        format_func=lambda x: f"★ {int(x)}" if x.is_integer() else f"★ {x}",
                        key=f"rec_slider_{mid}",
                        label_visibility="collapsed"
                    )
                with c_btn:
                    if st.button("Rate", key=f"rec_btn_{mid}", use_container_width=True, type="primary"):
                        db.upsert_rating(user_id, mid, rate_val)
                        st.toast(f"Rated '{title}' with {rate_val} ★! Recalculating...", icon="🎉")
                        st.rerun()

            st.markdown("<hr style='margin: 10px 0; border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
