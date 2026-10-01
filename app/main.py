"""
Main entry point for the Movie Recommendation System Streamlit application.
Features a modern cinema UI, secure auth, demo profiles, and an interactive onboarding flow.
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
from app.utils import (
    init_session,
    render_sidebar,
    apply_custom_styles,
    render_genre_badges,
    get_cached_movies
)

st.set_page_config(
    page_title="MovieRecSys · AI Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_session()
apply_custom_styles()
render_sidebar()

# Hero Banner
st.markdown(
    """
    <div class="hero-banner">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
            <div>
                <div class="hero-title">🎬 Movie Recommendation System</div>
                <div class="hero-subtitle">
                    Personalized discovery powered by <b>User-Based</b>, <b>Item-Based</b> & <b>SVD Collaborative Filtering</b>.
                </div>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                <span class="genre-badge" style="background-color: #3b82f6;">⭐ 100K Ratings</span>
                <span class="genre-badge" style="background-color: #8b5cf6;">🎥 1,682 Movies</span>
                <span class="genre-badge" style="background-color: #10b981;">⚡ Sub-5ms SVD</span>
                <span class="genre-badge" style="background-color: #f59e0b;">🗄️ SQLite DB</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

user = st.session_state.get("user")

if user is None:
    # Not logged in
    st.subheader("👋 Welcome! Choose your path:")
    
    tab_demo, tab_login, tab_register = st.tabs(["🚀 Instant Demo Profiles", "🔑 Sign In", "📝 Create New Account"])

    with tab_demo:
        st.markdown(
            """
            <div style="margin-bottom: 16px; color: #94a3b8;">
                Select one of the pre-seeded MovieLens profiles below to test personalized recommendations instantly with pre-existing tastes:
            </div>
            """,
            unsafe_allow_html=True
        )

        demo_personas = [
            {"id": 1, "name": "User 1 (Classic Film Lover)", "ratings": 272, "fav": "Drama / Sci-Fi", "desc": "Eclectic cinephile who rated Star Wars, Toy Story, and classic dramas."},
            {"id": 2, "name": "User 2 (Modern Action & Crime)", "ratings": 62, "fav": "Action / Crime", "desc": "Focused rater with sharp ratings on 90s blockbusters and thrillers."},
            {"id": 5, "name": "User 5 (Sci-Fi & Fantasy Explorer)", "ratings": 175, "fav": "Sci-Fi / Adventure", "desc": "Big fan of genre films, cult classics, and animated adventures."}
        ]

        cols = st.columns(3)
        for idx, p in enumerate(demo_personas):
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="movie-card" style="min-height: 190px;">
                        <h4 style="margin: 0 0 6px 0; color: #f8fafc;">👤 {p['name']}</h4>
                        <p style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">{p['desc']}</p>
                        <div style="margin-bottom: 12px;">
                            <span class="genre-badge" style="background-color: #4f46e5;">📊 {p['ratings']} Ratings</span>
                            <span class="genre-badge" style="background-color: #059669;">❤️ {p['fav']}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                if st.button(f"Log In as {p['name'].split()[1]}", key=f"demo_btn_{p['id']}", use_container_width=True, type="primary"):
                    st.session_state["user"] = {
                        "user_id": p["id"],
                        "username": f"user_{p['id']}"
                    }
                    st.toast(f"Welcome back, user_{p['id']}!", icon="🎉")
                    st.rerun()

        st.markdown("---")
        st.caption("💡 **Tip**: Or register a fresh account to experience the **Interactive Onboarding & Cold Start Flow**!")

    with tab_login:
        col_form, _ = st.columns([2, 1])
        with col_form:
            with st.form("login_form"):
                st.markdown("#### Sign In with Existing Account")
                username = st.text_input("Username").strip()
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In 🚪", use_container_width=True, type="primary")
                
                if submitted:
                    if not username or not password:
                        st.error("Please enter your username and password.")
                    else:
                        user_record = db.get_user(username)
                        if user_record and auth.verify_password(password, user_record["password_hash"]):
                            st.session_state["user"] = {
                                "user_id": user_record["user_id"],
                                "username": user_record["username"]
                            }
                            st.toast(f"Logged in as {username}!", icon="✅")
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")

    with tab_register:
        col_reg, _ = st.columns([2, 1])
        with col_reg:
            with st.form("register_form"):
                st.markdown("#### Create a New Account")
                new_username = st.text_input("Choose Username").strip()
                new_password = st.text_input("Choose Password", type="password")
                confirm_password = st.text_input("Confirm Password", type="password")
                reg_submitted = st.form_submit_button("Register & Begin Onboarding ✨", use_container_width=True, type="primary")
                
                if reg_submitted:
                    if not new_username or not new_password:
                        st.error("Please fill in all fields.")
                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")
                    elif len(new_password) < 4:
                        st.error("Password must be at least 4 characters.")
                    elif db.get_user(new_username) is not None:
                        st.error(f"Username '{new_username}' is already taken.")
                    else:
                        hashed_pw = auth.hash_password(new_password)
                        uid = db.add_user(new_username, hashed_pw)
                        st.session_state["user"] = {
                            "user_id": uid,
                            "username": new_username
                        }
                        st.balloons()
                        st.success(f"Welcome to MovieRecSys, {new_username}!")
                        st.rerun()

else:
    # Authenticated User View
    user_id = user["user_id"]
    username = user["username"]
    user_ratings = db.get_user_ratings(user_id)
    rating_count = len(user_ratings)

    # Check onboarding requirement
    if rating_count < config.MIN_RATINGS_FOR_PERSONALIZATION:
        needed = config.MIN_RATINGS_FOR_PERSONALIZATION - rating_count
        progress_val = min(1.0, rating_count / config.MIN_RATINGS_FOR_PERSONALIZATION)

        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, rgba(234, 179, 8, 0.15), rgba(180, 83, 9, 0.2)); border: 1px solid rgba(234, 179, 8, 0.4); border-radius: 14px; padding: 20px; margin-bottom: 20px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h3 style="margin: 0; color: #facc15;">🌟 Welcome to Onboarding, {username}!</h3>
                        <p style="margin: 4px 0 0 0; color: #fef08a;">
                            You have rated <b>{rating_count}</b> movie{'s' if rating_count == 1 else ''}. 
                            Rate at least <b>{needed} more</b> popular movie{'s' if needed > 1 else ''} below to unlock personalized recommendations!
                        </p>
                    </div>
                    <div style="text-align: right;">
                        <span class="score-badge" style="font-size: 1.1rem;">{rating_count} / {config.MIN_RATINGS_FOR_PERSONALIZATION} Rated</span>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.progress(progress_val)

        st.subheader("⭐ Tap to Rate 5 to 10 Popular Movies")
        
        onboarding_picks = [
            (50, "Star Wars (1977)", "Action|Adventure|Sci-Fi", 1977, "🚀"),
            (1, "Toy Story (1995)", "Animation|Children's|Comedy", 1995, "🤠"),
            (56, "Pulp Fiction (1994)", "Crime|Drama", 1994, "💼"),
            (100, "Fargo (1996)", "Crime|Drama|Thriller", 1996, "❄️"),
            (313, "Titanic (1997)", "Action|Drama|Romance", 1997, "🚢"),
            (82, "Jurassic Park (1993)", "Action|Adventure|Sci-Fi", 1993, "🦖"),
            (71, "Lion King, The (1994)", "Animation|Children's|Musical", 1994, "🦁"),
            (127, "Godfather, The (1972)", "Action|Crime|Drama", 1972, "🌹"),
            (98, "Silence of the Lambs, The (1991)", "Drama|Thriller", 1991, "🦋"),
            (174, "Raiders of the Lost Ark (1981)", "Action|Adventure", 1981, "🏺")
        ]

        with st.form("onboarding_grid_form"):
            cols = st.columns(2)
            ratings_to_submit = {}

            for idx, (mid, title, genres, year, icon) in enumerate(onboarding_picks):
                col = cols[idx % 2]
                with col:
                    existing = user_ratings[user_ratings["movie_id"] == mid]
                    current_val = float(existing.iloc[0]["rating"]) if not existing.empty else 0.0
                    
                    st.markdown(
                        f"""
                        <div class="movie-card" style="padding: 14px; margin-bottom: 8px;">
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <div>
                                    <span style="font-size: 1.5rem; margin-right: 6px;">{icon}</span>
                                    <b style="font-size: 1.05rem; color: #f8fafc;">{title}</b>
                                </div>
                                <span style="color: #94a3b8; font-size: 0.85rem;">{year}</span>
                            </div>
                            <div style="margin-top: 6px;">{render_genre_badges(genres)}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    
                    choice = st.select_slider(
                        f"Rate {title}",
                        options=[0.0, 1.0, 2.0, 3.0, 4.0, 5.0],
                        value=current_val,
                        format_func=lambda x: "Not Seen / Skip" if x == 0.0 else f"★ {int(x)}.0" if x.is_integer() else f"★ {x}",
                        key=f"onb_slider_{mid}",
                        label_visibility="collapsed"
                    )
                    if choice > 0.0:
                        ratings_to_submit[mid] = choice

            st.write("")
            submit_btn = st.form_submit_button("Save Onboarding Ratings 🚀", use_container_width=True, type="primary")

            if submit_btn:
                if not ratings_to_submit:
                    st.error("Please rate at least one movie.")
                else:
                    for mid, r in ratings_to_submit.items():
                        db.upsert_rating(user_id, mid, r)
                    
                    new_count = len(db.get_user_ratings(user_id))
                    if new_count >= config.MIN_RATINGS_FOR_PERSONALIZATION:
                        st.balloons()
                        st.success(f"🎉 Onboarding complete! You rated {new_count} movies. Personalized Collaborative Filtering is now unlocked!")
                    else:
                        st.success(f"Saved {len(ratings_to_submit)} ratings! Rate {config.MIN_RATINGS_FOR_PERSONALIZATION - new_count} more to unlock personalization.")
                    st.rerun()

    else:
        # User Dashboard
        st.markdown(
            f"""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
                <div>
                    <h3 style="margin: 0; color: #f8fafc;">Welcome back, <b>{username}</b>! 👋</h3>
                    <p style="margin: 0; color: #94a3b8;">Your taste profile is active. Ready for your next cinema adventure?</p>
                </div>
                <span class="score-badge" style="background: rgba(16, 185, 129, 0.15); border-color: rgba(16, 185, 129, 0.4); color: #34d399;">
                    ✨ Personalized CF Active
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Stat cards
        avg_rating = round(float(user_ratings["rating"].mean()), 2)
        top_movie = user_ratings.sort_values("rating", ascending=False).iloc[0]["title"]
        
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-val" style="color: #60a5fa;">{rating_count}</div>
                    <div class="stat-label">Movies Rated</div>
                </div>
                """,
                unsafe_allow_html=True
            )
        with c2:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-val" style="color: #facc15;">{avg_rating} ★</div>
                    <div class="stat-label">Average Score</div>
                </div>
                """,
                unsafe_allow_html=True
            )
        with c3:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-val" style="color: #34d399;">3 Models</div>
                    <div class="stat-label">Ready to Recommend</div>
                </div>
                """,
                unsafe_allow_html=True
            )
        with c4:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-val" style="color: #c084fc; font-size: 1.1rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                        {top_movie}
                    </div>
                    <div class="stat-label">Your Top Pick</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("<br>", unsafe_allow_html=True)
        st.subheader("🚀 Quick Actions")

        a1, a2, a3 = st.columns(3)
        with a1:
            st.markdown(
                """
                <div class="movie-card">
                    <h4>🎯 Get Recommendations</h4>
                    <p style="color: #94a3b8; font-size: 0.9rem;">Run SVD or Collaborative Filtering to discover unseen movies matching your taste.</p>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.page_link("pages/3_Recommendations.py", label="Generate Recommendations 🎯", use_container_width=True)

        with a2:
            st.markdown(
                """
                <div class="movie-card">
                    <h4>🔍 Browse Catalog</h4>
                    <p style="color: #94a3b8; font-size: 0.9rem;">Search 1,600+ titles, filter by genre or era, and rate movies in real-time.</p>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.page_link("pages/1_Browse.py", label="Browse Movies 🔍", use_container_width=True)

        with a3:
            st.markdown(
                """
                <div class="movie-card">
                    <h4>📊 Model Benchmarks</h4>
                    <p style="color: #94a3b8; font-size: 0.9rem;">Inspect RMSE, MAE, Precision@K and Recall@K comparison charts.</p>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.page_link("pages/4_Model_Comparison.py", label="View Model Metrics 📊", use_container_width=True)
