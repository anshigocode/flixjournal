"""
My Ratings page (app/pages/2_My_Ratings.py).
Interactive rating management and analytics dashboard with inline edit and delete capabilities.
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
    require_auth
)

st.set_page_config(page_title="My Ratings · MovieRecSys", page_icon="⭐", layout="wide")
init_session()
apply_custom_styles()
render_sidebar()

user = require_auth()
user_id = user["user_id"]
username = user["username"]

st.title("⭐ My Rating History & Taste Profile")
st.caption(f"Manage ratings and explore taste statistics for **{username}**.")

ratings_df = db.get_user_ratings(user_id)

if ratings_df.empty:
    st.markdown(
        """
        <div class="hero-banner" style="text-align: center; padding: 40px 20px;">
            <span style="font-size: 3rem;">🍿</span>
            <h3 style="margin-top: 10px; color: #f8fafc;">No Ratings Yet!</h3>
            <p style="color: #94a3b8; max-width: 500px; margin: 0 auto 20px auto;">
                You haven't rated any movies yet. Explore the movie catalog to rate your favorites or complete onboarding.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
    col_cta, _ = st.columns([1, 2])
    with col_cta:
        st.page_link("pages/1_Browse.py", label="Explore Catalog & Start Rating 🔍", use_container_width=True)

else:
    # Analytics Overview
    total_rated = len(ratings_df)
    mean_rating = round(float(ratings_df["rating"].mean()), 2)
    top_movie = ratings_df.sort_values(by="rating", ascending=False).iloc[0]["title"]

    # Calculate top genre
    all_user_genres = []
    for g_str in ratings_df["genres"].dropna():
        all_user_genres.extend([g.strip() for g in g_str.split("|") if g.strip() != "Unknown"])
    top_genre = pd.Series(all_user_genres).value_counts().index[0] if all_user_genres else "General"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-val" style="color: #60a5fa;">{total_rated}</div>
                <div class="stat-label">Titles Rated</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-val" style="color: #facc15;">{mean_rating} ★</div>
                <div class="stat-label">Mean Rating</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c3:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-val" style="color: #ec4899;">{top_genre}</div>
                <div class="stat-label">Favorite Genre</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with c4:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-val" style="color: #34d399; font-size: 1.15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                    {top_movie}
                </div>
                <div class="stat-label">Top Rated Pick</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Rating distribution visualization
    with st.expander("📊 Taste Analytics & Rating Spread", expanded=True):
        col_chart, col_genre_chart = st.columns([1, 1])

        with col_chart:
            st.markdown("##### Rating Score Distribution")
            rating_counts = ratings_df["rating"].value_counts().reset_index()
            rating_counts.columns = ["Rating", "Count"]
            rating_counts["Rating_Str"] = rating_counts["Rating"].astype(str) + " ★"

            bar_chart = alt.Chart(rating_counts).mark_bar(
                cornerRadiusTopLeft=6,
                cornerRadiusTopRight=6,
                color="#6366f1"
            ).encode(
                x=alt.X("Rating_Str:N", sort=["1.0 ★", "2.0 ★", "3.0 ★", "4.0 ★", "5.0 ★"], title="Score Given"),
                y=alt.Y("Count:Q", title="Number of Titles"),
                tooltip=["Rating_Str", "Count"]
            ).properties(height=220)
            st.altair_chart(bar_chart, use_container_width=True)

        with col_genre_chart:
            st.markdown("##### Most Frequently Rated Genres")
            if all_user_genres:
                genre_df = pd.Series(all_user_genres).value_counts().head(6).reset_index()
                genre_df.columns = ["Genre", "Count"]
                genre_chart = alt.Chart(genre_df).mark_bar(
                    cornerRadiusTopLeft=6,
                    cornerRadiusTopRight=6,
                    color="#f43f5e"
                ).encode(
                    x=alt.X("Count:Q", title="Movies in Genre"),
                    y=alt.Y("Genre:N", sort="-x", title=""),
                    tooltip=["Genre", "Count"]
                ).properties(height=220)
                st.altair_chart(genre_chart, use_container_width=True)

    st.markdown("---")

    # Filter and search tools
    st.subheader("🎬 Your Rated Movies")
    f_col1, f_col2 = st.columns([2, 1.5])
    with f_col1:
        search_filter = st.text_input("Filter by movie title:", placeholder="Search your rated movies...").strip().lower()
    with f_col2:
        score_filter = st.selectbox(
            "Filter by Score:",
            options=["All Ratings", "5.0 ★ Only", "4.0 ★ & Above", "3.0 ★ & Below"],
            index=0
        )

    displayed_df = ratings_df.copy()
    if search_filter:
        displayed_df = displayed_df[displayed_df["title"].str.lower().str.contains(search_filter)]
    if score_filter == "5.0 ★ Only":
        displayed_df = displayed_df[displayed_df["rating"] == 5.0]
    elif score_filter == "4.0 ★ & Above":
        displayed_df = displayed_df[displayed_df["rating"] >= 4.0]
    elif score_filter == "3.0 ★ & Below":
        displayed_df = displayed_df[displayed_df["rating"] <= 3.0]

    st.caption(f"Showing **{len(displayed_df)}** of **{total_rated}** total ratings.")

    for idx, row in displayed_df.iterrows():
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        curr_rating = float(row["rating"])
        time_str = str(row["timestamp"])[:10]

        with st.container():
            col_info, col_edit, col_del = st.columns([6, 3, 1])

            with col_info:
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: baseline; gap: 10px;">
                        <h4 style="margin: 0; color: #f8fafc;">{title}</h4>
                        <span style="color: #94a3b8; font-size: 0.85rem;">({year})</span>
                    </div>
                    <div style="margin: 4px 0 8px 0;">{render_genre_badges(genres)}</div>
                    <p style="margin: 0; color: #94a3b8; font-size: 0.8rem;">Rated on: <code>{time_str}</code></p>
                    """,
                    unsafe_allow_html=True
                )

            with col_edit:
                c_slider, c_btn = st.columns([2, 1])
                with c_slider:
                    new_val = st.select_slider(
                        f"Edit rating for {mid}",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        value=curr_rating,
                        format_func=lambda x: f"★ {int(x)}" if x.is_integer() else f"★ {x}",
                        key=f"edit_slider_{mid}",
                        label_visibility="collapsed"
                    )
                with c_btn:
                    if st.button("Update", key=f"upd_btn_{mid}", use_container_width=True):
                        db.upsert_rating(user_id, mid, new_val)
                        st.toast(f"Updated '{title}' to {new_val} ★", icon="✅")
                        st.rerun()

            with col_del:
                if st.button("🗑️", key=f"del_btn_{mid}", help=f"Delete rating for {title}", use_container_width=True):
                    db.delete_rating(user_id, mid)
                    st.toast(f"Removed rating for '{title}'", icon="🗑️")
                    st.rerun()

            st.markdown("<hr style='margin: 10px 0; border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
