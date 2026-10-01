"""
Main entry point for the Movie Recommendation System Streamlit application.
Handles authentication, user session management, and new user onboarding.
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db, auth
from app.utils import init_session, render_sidebar, get_cached_movies

st.set_page_config(
    page_title="Movie Recommendation System",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_session()
render_sidebar()

st.title("🎬 Movie Recommendation System")
st.caption("Collaborative Filtering Engine powered by MovieLens 100K, SQLite & Streamlit")

user = st.session_state.get("user")

if user is None:
    # Authentication view
    st.subheader("Welcome! Please sign in or create an account to begin.")
    
    tab_login, tab_register, tab_demo = st.tabs(["🔑 Log In", "📝 Register New User", "🚀 Instant Demo Login"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username").strip()
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log In", use_container_width=True)
            
            if submitted:
                if not username or not password:
                    st.error("Please provide both username and password.")
                else:
                    user_record = db.get_user(username)
                    if user_record and auth.verify_password(password, user_record["password_hash"]):
                        st.session_state["user"] = {
                            "user_id": user_record["user_id"],
                            "username": user_record["username"]
                        }
                        st.success(f"Welcome back, {username}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

    with tab_register:
        with st.form("register_form"):
            new_username = st.text_input("Choose Username").strip()
            new_password = st.text_input("Choose Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            reg_submitted = st.form_submit_button("Register", use_container_width=True)
            
            if reg_submitted:
                if not new_username or not new_password:
                    st.error("Please fill in all fields.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                elif len(new_password) < 4:
                    st.error("Password must be at least 4 characters long.")
                elif db.get_user(new_username) is not None:
                    st.error(f"Username '{new_username}' is already taken. Please choose another.")
                else:
                    hashed_pw = auth.hash_password(new_password)
                    uid = db.add_user(new_username, hashed_pw)
                    st.session_state["user"] = {
                        "user_id": uid,
                        "username": new_username
                    }
                    st.success(f"Account created successfully! Welcome, {new_username}.")
                    st.rerun()

    with tab_demo:
        st.info("Pick an existing seeded MovieLens user to test recommendations immediately, or enter as a brand new user.")
        col1, col2 = st.columns(2)
        with col1:
            demo_user_id = st.selectbox(
                "Select a seeded MovieLens user profile:",
                options=[1, 2, 3, 5, 10, 50, 100, 200, 300, 500],
                format_func=lambda x: f"User {x} (Historical MovieLens user)"
            )
            if st.button("Log In as Selected User", use_container_width=True):
                st.session_state["user"] = {
                    "user_id": demo_user_id,
                    "username": f"user_{demo_user_id}"
                }
                st.success(f"Logged in as user_{demo_user_id}!")
                st.rerun()
        with col2:
            st.markdown(
                "**Demo Credentials:**\n"
                "- All seeded users (user_1 .. user_943) have password: `movielens`.\n"
                "- They already have 20+ ratings across classic movies.\n"
                "- Or register a new user to test the **Cold Start Onboarding Flow**!"
            )

else:
    # User is logged in
    user_id = user["user_id"]
    username = user["username"]
    user_ratings = db.get_user_ratings(user_id)
    rating_count = len(user_ratings)

    st.markdown(f"### Hello, **{username}**! 👋")
    
    # Check if onboarding is needed (< 5 ratings)
    if rating_count < config.MIN_RATINGS_FOR_PERSONALIZATION:
        st.warning(
            f"🌟 **New User Onboarding**: You have rated **{rating_count}** movies. "
            f"Please rate at least **{config.MIN_RATINGS_FOR_PERSONALIZATION}** popular movies below "
            "so our collaborative filtering algorithms can personalize your recommendations!"
        )

        st.subheader("⭐ Rate 5 to 10 Diverse Popular Movies")
        
        # Curate 10 popular, diverse movies for onboarding
        popular_movies = [
            (50, "Star Wars (1977)", "Action|Adventure|Sci-Fi"),
            (1, "Toy Story (1995)", "Animation|Children's|Comedy"),
            (56, "Pulp Fiction (1994)", "Crime|Drama"),
            (100, "Fargo (1996)", "Crime|Drama|Thriller"),
            (313, "Titanic (1997)", "Action|Drama|Romance"),
            (82, "Jurassic Park (1993)", "Action|Adventure|Sci-Fi"),
            (71, "Lion King, The (1994)", "Animation|Children's|Musical"),
            (127, "Godfather, The (1972)", "Action|Crime|Drama"),
            (98, "Silence of the Lambs, The (1991)", "Drama|Thriller"),
            (286, "English Patient, The (1996)", "Drama|Romance|War")
        ]

        with st.form("onboarding_form"):
            ratings_to_submit = {}
            cols = st.columns(2)
            
            for idx, (mid, title, genres) in enumerate(popular_movies):
                col = cols[idx % 2]
                with col:
                    st.markdown(f"**{title}** (`{genres}`)")
                    # Check if already rated
                    existing = user_ratings[user_ratings["movie_id"] == mid]
                    default_val = float(existing.iloc[0]["rating"]) if not existing.empty else 0.0
                    
                    choice = st.select_slider(
                        f"Your rating for {title}",
                        options=[0.0, 1.0, 2.0, 3.0, 4.0, 5.0],
                        value=default_val,
                        format_func=lambda x: "Not Seen / Skip" if x == 0.0 else f"{int(x)} ⭐" if x.is_integer() else f"{x} ⭐",
                        key=f"onboard_rate_{mid}",
                        label_visibility="collapsed"
                    )
                    if choice > 0.0:
                        ratings_to_submit[mid] = choice
                    st.write("")

            submit_onboarding = st.form_submit_button("Save Onboarding Ratings 🚀", use_container_width=True)

            if submit_onboarding:
                if not ratings_to_submit:
                    st.error("Please rate at least one movie.")
                else:
                    for mid, r in ratings_to_submit.items():
                        db.upsert_rating(user_id, mid, r)
                    st.success(f"Saved {len(ratings_to_submit)} ratings successfully!")
                    st.rerun()

    else:
        # Full dashboard view
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Ratings", rating_count)
        with col2:
            avg_given = round(float(user_ratings["rating"].mean()), 2) if not user_ratings.empty else 0.0
            st.metric("Your Average Rating", f"{avg_given} ⭐")
        with col3:
            st.metric("Recommendation Status", "Personalized CF Active ✅")
        with col4:
            st.metric("Personalization Threshold", f"Met ({rating_count}/{config.MIN_RATINGS_FOR_PERSONALIZATION})")

        st.markdown("---")
        st.subheader("🧭 Navigate to:")
        nav_col1, nav_col2, nav_col3 = st.columns(3)
        with nav_col1:
            st.markdown("### 🔍 Browse Catalog")
            st.write("Search thousands of movies, filter by genre and release year, and submit live ratings.")
            st.page_link("pages/1_Browse.py", label="Go to Browse Movies", icon="🔍")
        with nav_col2:
            st.markdown("### 🎯 Recommendations")
            st.write("Get personalized Top-N movie recommendations using User-Based CF, Item-Based CF, or SVD.")
            st.page_link("pages/3_Recommendations.py", label="Get Recommendations", icon="🎯")
        with nav_col3:
            st.markdown("### 📊 Model Comparison")
            st.write("Examine RMSE, MAE, Precision@K, and Recall@K performance benchmarks.")
            st.page_link("pages/4_Model_Comparison.py", label="View Benchmark", icon="📊")
