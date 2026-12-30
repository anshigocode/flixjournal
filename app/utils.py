"""
app/utils.py
────────────
Session helpers, caching wrappers, sidebar renderer.
All styling is centralized in app/styles.py and app/components.py.
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any

import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from src.recommender import RecommenderService

# ── Backward-compat alias ──────────────────────────────────────────────────────
def apply_custom_styles() -> None:
    """No-op kept for backward compatibility."""
    pass

# ── Cached data loaders ────────────────────────────────────────────────────────
@st.cache_resource
def get_recommender_service() -> RecommenderService:
    return RecommenderService()

@st.cache_data(ttl=3600)
def get_cached_movies() -> pd.DataFrame:
    conn = db.get_connection()
    df = pd.read_sql_query("""
        SELECT m.movie_id, m.title, m.genres, m.release_year, m.poster_url,
               COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
               COUNT(r.rating) AS rating_count
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        GROUP BY m.movie_id
        ORDER BY rating_count DESC, m.movie_id ASC
    """, conn)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_evaluation_results() -> Optional[pd.DataFrame]:
    if config.RESULTS_PATH.exists():
        df = pd.read_csv(config.RESULTS_PATH)
        df.columns = [c.strip() for c in df.columns]
        if "Model" in df.columns:
            df = df.rename(columns={"Model": "model"})
        return df
    return None

# ── Session helpers ────────────────────────────────────────────────────────────
def init_session() -> None:
    if "user" not in st.session_state:
        st.session_state["user"] = None

def require_auth() -> Optional[Dict[str, Any]]:
    init_session()
    user = st.session_state.get("user")
    if user is None:
        st.warning("Please sign in on the **Home** page to access this feature.")
        st.stop()
    return user

# ── Sidebar renderer ───────────────────────────────────────────────────────────
def render_sidebar() -> None:
    init_session()
    user = st.session_state.get("user")

    # Wordmark
    st.sidebar.markdown(
        '<div class="mrs-sb-logo">'
        '<span class="mrs-sb-name">Flix<em>Journal</em></span>'
        '<span class="mrs-sb-sub">AI Cinema RecSys</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<hr/>', unsafe_allow_html=True)

    if user:
        user_ratings = db.get_user_ratings(user["user_id"])
        rating_count = len(user_ratings)
        avg_r = round(float(user_ratings["rating"].mean()), 1) if not user_ratings.empty else 0.0

        st.sidebar.markdown(
            f'<div class="mrs-sb-user">'
            f'<div class="mrs-sb-user-name">👤 {user["username"]}</div>'
            f'<div class="mrs-sb-user-role">Taste Engine Live ✦</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        c1, c2 = st.sidebar.columns(2)
        with c1:
            st.metric("Rated", rating_count)
        with c2:
            st.metric("Avg ★", f"{avg_r}")

        min_r = config.MIN_RATINGS_FOR_PERSONALIZATION
        if rating_count < min_r:
            needed = min_r - rating_count
            st.sidebar.markdown(
                f'<p style="font-size:0.75rem;font-family:var(--font-mono);color:var(--text-muted);margin:10px 0 6px;">'
                f'Rate <b style="color:var(--lime);">{needed} more</b> film(s) to calibrate taste profile.</p>',
                unsafe_allow_html=True,
            )
            st.sidebar.progress(min(1.0, rating_count / min_r))
        else:
            st.sidebar.markdown(
                '<div style="font-size:0.75rem;font-family:var(--font-mono);color:#060d0a;background:var(--lime);'
                'border-radius:999px;padding:6px 12px;font-weight:700;text-align:center;margin:10px 0 12px;'
                'box-shadow:0 0 16px rgba(182,255,59,0.4);">'
                '✦ TASTE CALIBRATED 100%</div>',
                unsafe_allow_html=True,
            )

        st.sidebar.markdown('<div style="height:6px;"></div>', unsafe_allow_html=True)
        if st.sidebar.button("Sign Out", use_container_width=True, key="sb_logout"):
            st.session_state["user"] = None
            st.rerun()
    else:
        st.sidebar.markdown(
            '<div style="font-size:0.82rem;color:var(--text-muted);padding:8px 0;">'
            'Guest mode — sign in or create an account on <b>Home</b>.'
            '</div>',
            unsafe_allow_html=True,
        )

    st.sidebar.markdown('<hr/>', unsafe_allow_html=True)
    st.sidebar.markdown(
        '<div style="font-size:0.72rem;font-family:var(--font-mono);color:var(--text-muted);line-height:1.8;">'
        '<div style="font-weight:700;letter-spacing:0.12em;text-transform:uppercase;'
        'color:var(--lime);margin-bottom:6px;">Active Engines</div>'
        '<div><span style="color:var(--lime);">●</span> Hybrid CF + Content</div>'
        '<div><span style="color:var(--lavender);">●</span> SVD Latent Matrix</div>'
        '<div><span style="color:var(--pink);">●</span> Item-Based Cosine</div>'
        '<div><span style="color:#38bdf8;">●</span> User-Based Pearson</div>'
        '<div><span style="color:var(--mint);">●</span> Bayesian Fallback</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<hr/>', unsafe_allow_html=True)
    st.sidebar.markdown(
        '<div style="font-size:0.68rem;color:var(--text-muted);line-height:1.4;display:flex;align-items:center;gap:10px;padding:4px 0;">'
        '<img src="https://www.themoviedb.org/assets/2/v4/logos/v2/blue_square_2-d537fb228cf3ded904ef09b136fe3fec72548ebc1fea3fbbd1ad9e36364db38b.svg" width="32" style="border-radius:4px;flex-shrink:0;" alt="TMDB Logo"/>'
        '<div>This product uses the TMDB API but is not endorsed or certified by TMDB.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
