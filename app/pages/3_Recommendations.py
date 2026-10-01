"""
Recommendations page (app/pages/3_Recommendations.py).
Provides personalized Top-N movie recommendations using User-Based CF, Item-Based CF,
or SVD Matrix Factorization, with Bayesian fallback for cold-start users.
Includes inline rating widgets directly in the recommendations list.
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
from app.utils import init_session, render_sidebar, require_auth, get_recommender_service

st.set_page_config(page_title="Movie Recommendations", page_icon="🎯", layout="wide")
init_session()
render_sidebar()

user = require_auth()
user_id = user["user_id"]
username = user["username"]

st.title("🎯 Personalized Movie Recommendations")
st.caption("Generate Top-N recommendations tailored to your taste profile.")

# Service instance (cached via st.cache_resource)
service = get_recommender_service()

# Configuration Controls
with st.container():
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    
    with col1:
        model_choice = st.selectbox(
            "Select Recommendation Algorithm:",
            options=["SVD (Matrix Factorization)", "Item-Based CF", "User-Based CF"],
            index=0,
            help="SVD uses latent taste factors, Item-Based CF finds movies similar to what you liked, and User-Based CF looks at users with similar taste."
        )
    with col2:
        top_n = st.slider("Number of Recommendations (Top-N):", min_value=5, max_value=30, value=config.DEFAULT_TOP_N, step=5)
    with col3:
        available_genres = ["All"] + [g for g in GENRE_NAMES if g != "unknown"]
        genre_filter = st.selectbox("Genre Filter:", available_genres)
    with col4:
        st.write("")
        st.write("")
        refresh_btn = st.button("🔄 Refresh Recs", use_container_width=True)

st.markdown("---")

# Measure inference latency
start_time = time.perf_counter()
recs_df, is_fallback, status_msg = service.get_recommendations(
    user_id=user_id,
    model_name=model_choice,
    n=top_n,
    genre=genre_filter if genre_filter != "All" else None
)
latency_ms = (time.perf_counter() - start_time) * 1000

if is_fallback:
    st.warning(f"⚠️ {status_msg}")
else:
    st.success(f"✨ {status_msg} *(Inference latency: {latency_ms:.1f} ms)*")

if recs_df.empty:
    st.info("No recommendations found matching your criteria. Try changing the genre filter or rating more movies.")
else:
    st.subheader(f"Top {len(recs_df)} Recommendations for You")
    
    for rank, (idx, row) in enumerate(recs_df.iterrows(), 1):
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        pred_rating = float(row["predicted_rating"])

        with st.container():
            col_rank, col_details, col_pred, col_rate = st.columns([1, 6, 2, 3])
            
            with col_rank:
                st.markdown(f"### `#{rank}`")
                
            with col_details:
                st.markdown(f"#### {title} ({year})")
                st.caption(f"🏷️ Genres: `{genres}`")

            with col_pred:
                st.metric("Predicted Score", f"{pred_rating:.2f} ⭐")

            with col_rate:
                st.caption("Rate right now:")
                c_sel, c_btn = st.columns([2, 2])
                with c_sel:
                    rate_val = st.selectbox(
                        "Rate",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        index=4,
                        key=f"rec_rate_sel_{mid}",
                        label_visibility="collapsed"
                    )
                with c_btn:
                    if st.button("Rate ⭐", key=f"rec_rate_btn_{mid}"):
                        db.upsert_rating(user_id, mid, rate_val)
                        st.toast(f"Rated '{title}' with {rate_val} ⭐! Updating recommendations...", icon="🎉")
                        st.rerun()

            st.divider()
