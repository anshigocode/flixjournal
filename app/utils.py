"""
Shared utilities, session helpers, and Streamlit caching for the web application.
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any
import streamlit as st
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from src.recommender import RecommenderService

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
        st.session_state["user"] = None  # Dict: {"user_id": int, "username": str}
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Home"

def require_auth() -> Optional[Dict[str, Any]]:
    """Checks if a user is logged in. If not, shows an info alert and stops execution."""
    init_session()
    user = st.session_state.get("user")
    if user is None:
        st.warning("⚠️ Please log in or select a demo user on the **Home** page to access this feature.")
        st.stop()
    return user

def render_sidebar():
    """Renders persistent user status and navigation assistance in the sidebar."""
    init_session()
    user = st.session_state.get("user")
    st.sidebar.title("🎬 Movie RecSys")
    st.sidebar.caption("Collaborative Filtering Engine")
    st.sidebar.markdown("---")
    
    if user:
        st.sidebar.success(f"👤 Logged in as: **{user['username']}**")
        user_ratings = db.get_user_ratings(user["user_id"])
        rating_count = len(user_ratings)
        st.sidebar.metric("Your Total Ratings", rating_count)
        
        if rating_count < config.MIN_RATINGS_FOR_PERSONALIZATION:
            needed = config.MIN_RATINGS_FOR_PERSONALIZATION - rating_count
            st.sidebar.warning(f"Rate **{needed}** more movie{'s' if needed > 1 else ''} to unlock personalized CF recommendations!")
        else:
            st.sidebar.info("✨ Personalized CF active!")
            
        if st.sidebar.button("Log Out", key="sidebar_logout_btn"):
            st.session_state["user"] = None
            st.rerun()
    else:
        st.sidebar.info("🔒 Not logged in. Go to the Home page to register, log in, or choose a demo profile.")
        
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "**Models Available:**\n"
        "- 🧠 SVD Matrix Factorization\n"
        "- 🎯 Item-Based CF (Cosine)\n"
        "- 👥 User-Based CF (Pearson)\n"
        "- 🌟 Bayesian Fallback (< 5 ratings)"
    )
