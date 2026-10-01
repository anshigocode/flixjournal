"""
Shared utilities, custom styling, session helpers, and Streamlit caching for the web application.
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any, List
import streamlit as st
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from src.recommender import RecommenderService

GENRE_COLORS = {
    "Action": "#ef4444",
    "Adventure": "#f97316",
    "Animation": "#8b5cf6",
    "Children's": "#ec4899",
    "Comedy": "#f59e0b",
    "Crime": "#64748b",
    "Documentary": "#14b8a6",
    "Drama": "#6366f1",
    "Fantasy": "#a855f7",
    "Film-Noir": "#475569",
    "Horror": "#dc2626",
    "Musical": "#d946ef",
    "Mystery": "#0ea5e9",
    "Romance": "#f43f5e",
    "Sci-Fi": "#06b6d4",
    "Thriller": "#ea580c",
    "War": "#78716c",
    "Western": "#b45309",
    "Unknown": "#6b7280"
}

def apply_custom_styles():
    """Applies modern, cinema-inspired CSS styling to Streamlit components."""
    css = """
    <style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main container background glow */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* Gradient Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.95) 100%);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 28px 32px;
        margin-bottom: 24px;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5);
        backdrop-filter: blur(12px);
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(90deg, #60a5fa, #a78bfa, #f472b6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 8px;
    }
    .hero-subtitle {
        color: #94a3b8;
        font-size: 1.05rem;
        margin-bottom: 0;
    }

    /* Movie Cards */
    .movie-card {
        background: rgba(30, 41, 59, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 16px;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
    }
    .movie-card:hover {
        transform: translateY(-4px);
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 12px 24px -4px rgba(0, 0, 0, 0.4), 0 0 15px rgba(96, 165, 250, 0.15);
    }
    .movie-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #f8fafc;
        margin-bottom: 6px;
        line-height: 1.3;
    }
    .movie-meta {
        font-size: 0.85rem;
        color: #94a3b8;
        margin-bottom: 10px;
    }

    /* Badges */
    .genre-badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 9999px;
        font-size: 0.72rem;
        font-weight: 600;
        margin-right: 5px;
        margin-bottom: 5px;
        color: #ffffff;
        background-color: #475569;
        text-shadow: 0 1px 2px rgba(0,0,0,0.4);
    }
    .score-badge {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        background: linear-gradient(135deg, rgba(234, 179, 8, 0.15), rgba(202, 138, 4, 0.25));
        border: 1px solid rgba(234, 179, 8, 0.4);
        color: #facc15;
        padding: 4px 10px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .rank-pill {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 50%;
        background: linear-gradient(135deg, #3b82f6, #8b5cf6);
        color: white;
        font-weight: 800;
        font-size: 0.95rem;
        box-shadow: 0 2px 8px rgba(59, 130, 246, 0.4);
    }

    /* Stat Cards */
    .stat-card {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 20px;
        text-align: center;
    }
    .stat-val {
        font-size: 1.8rem;
        font-weight: 800;
        color: #f8fafc;
    }
    .stat-label {
        font-size: 0.85rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Buttons */
    .stButton>button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        transform: translateY(-1px);
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

def render_genre_badges(genres_str: str) -> str:
    """Generates styled HTML pill badges for genres."""
    if not isinstance(genres_str, str) or not genres_str:
        return ""
    genres = genres_str.split("|")
    badges = []
    for g in genres:
        g = g.strip()
        color = GENRE_COLORS.get(g, "#64748b")
        badges.append(f'<span class="genre-badge" style="background-color: {color};">{g}</span>')
    return "".join(badges)

@st.cache_resource
def get_recommender_service() -> RecommenderService:
    """Loads and caches the RecommenderService instance across app sessions."""
    return RecommenderService()

@st.cache_data(ttl=3600)
def get_cached_movies() -> pd.DataFrame:
    """Loads and caches movie catalog with summary stats."""
    conn = db.get_connection()
    query = """
        SELECT m.movie_id, m.title, m.genres, m.release_year,
               COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
               COUNT(r.rating) AS rating_count
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        GROUP BY m.movie_id
        ORDER BY rating_count DESC, m.movie_id ASC;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_evaluation_results() -> Optional[pd.DataFrame]:
    """Loads evaluation results from results.csv."""
    if config.RESULTS_PATH.exists():
        return pd.read_csv(config.RESULTS_PATH)
    return None

def init_session() -> None:
    """Initializes standard session variables."""
    if "user" not in st.session_state:
        st.session_state["user"] = None
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Home"

def require_auth() -> Optional[Dict[str, Any]]:
    """Checks if a user is logged in. If not, shows an info alert and stops execution."""
    init_session()
    user = st.session_state.get("user")
    if user is None:
        st.warning("⚠️ Please log in or select a demo profile on the **Home** page to access this feature.")
        st.stop()
    return user

def render_sidebar():
    """Renders persistent user status and navigation in the sidebar."""
    init_session()
    user = st.session_state.get("user")
    
    st.sidebar.markdown(
        """
        <div style="text-align: center; padding: 10px 0 16px 0;">
            <span style="font-size: 2.4rem;">🎬</span>
            <h2 style="margin: 0; font-size: 1.4rem; font-weight: 800; background: linear-gradient(90deg, #60a5fa, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                MovieRecSys
            </h2>
            <p style="margin: 0; color: #94a3b8; font-size: 0.8rem;">AI Collaborative Filtering</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.sidebar.markdown("---")
    
    if user:
        st.sidebar.markdown(
            f"""
            <div style="background: rgba(30, 41, 59, 0.7); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 12px; margin-bottom: 12px;">
                <p style="margin: 0; color: #94a3b8; font-size: 0.75rem; text-transform: uppercase;">Logged In Profile</p>
                <h4 style="margin: 2px 0 0 0; color: #f8fafc; font-size: 1.05rem;">👤 {user['username']}</h4>
            </div>
            """,
            unsafe_allow_html=True
        )
        
        user_ratings = db.get_user_ratings(user["user_id"])
        rating_count = len(user_ratings)
        
        c1, c2 = st.sidebar.columns(2)
        with c1:
            st.metric("Total Rated", rating_count)
        with c2:
            avg_r = round(float(user_ratings["rating"].mean()), 1) if not user_ratings.empty else 0.0
            st.metric("Avg Score", f"{avg_r} ★")

        if rating_count < config.MIN_RATINGS_FOR_PERSONALIZATION:
            needed = config.MIN_RATINGS_FOR_PERSONALIZATION - rating_count
            st.sidebar.warning(f"⭐ Rate **{needed}** more movie{'s' if needed > 1 else ''} to unlock personalized CF recommendations!")
            progress = min(1.0, rating_count / config.MIN_RATINGS_FOR_PERSONALIZATION)
            st.sidebar.progress(progress, text=f"Onboarding: {rating_count}/{config.MIN_RATINGS_FOR_PERSONALIZATION}")
        else:
            st.sidebar.success("✨ Personalized CF Active")
            
        if st.sidebar.button("Log Out", key="sidebar_logout_btn", use_container_width=True):
            st.session_state["user"] = None
            st.rerun()
    else:
        st.sidebar.info("🔒 Guest mode. Visit Home to log in or pick a demo user.")
        
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        """
        <div style="font-size: 0.85rem; color: #94a3b8;">
            <b>Active Algorithms:</b>
            <ul style="padding-left: 20px; margin-top: 6px;">
                <li>🧠 <b>SVD</b> (Matrix Factorization)</li>
                <li>🎯 <b>Item-Based CF</b> (Cosine)</li>
                <li>👥 <b>User-Based CF</b> (Pearson)</li>
                <li>🌟 <b>Bayesian Fallback</b> (< 5 ratings)</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )
