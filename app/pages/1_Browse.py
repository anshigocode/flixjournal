"""
Browse Movies page (app/pages/1_Browse.py).
Interactive movie catalog featuring quick genre pills, sorting options,
cinematic cards, and instant rate-in-place widgets persisting to SQLite.
"""

import sys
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
    get_cached_movies
)

st.set_page_config(page_title="Browse Movies · MovieRecSys", page_icon="🔍", layout="wide")
init_session()
apply_custom_styles()
render_sidebar()

st.title("🔍 Explore Movie Catalog")
st.caption("Browse 1,600+ classic movies, filter by genre or era, and rate movies to refine your recommendations.")

user = st.session_state.get("user")
user_id = user["user_id"] if user else None

# User ratings map for instant state reflection
user_ratings_map = {}
if user_id:
    user_ratings_df = db.get_user_ratings(user_id)
    if not user_ratings_df.empty:
        user_ratings_map = dict(zip(user_ratings_df["movie_id"], user_ratings_df["rating"]))

# Filter & Search Deck
with st.container():
    c_search, c_genre, c_year, c_sort = st.columns([2, 1.2, 1.4, 1.4])
    
    with c_search:
        search_query = st.text_input("🔍 Search by Title:", placeholder="e.g. Star Wars, Toy Story, Pulp Fiction...").strip()
        
    with c_genre:
        all_genres = ["All"] + [g for g in GENRE_NAMES if g != "unknown"]
        selected_genre = st.selectbox("🏷️ Genre Filter:", all_genres, index=0)
        
    with c_year:
        year_bounds = st.slider("📅 Release Era:", min_value=1920, max_value=1998, value=(1920, 1998))
        
    with c_sort:
        sort_by = st.selectbox(
            "⚡ Sort By:",
            options=["Most Popular", "Highest Rated", "Newest", "Oldest", "Title (A-Z)"],
            index=0
        )

# Pagination setup
PAGE_SIZE = 12
if "browse_page_idx" not in st.session_state:
    st.session_state["browse_page_idx"] = 0

# Fetch catalog data
all_movies = get_cached_movies()

# Filter by title
filtered_df = all_movies.copy()
if search_query:
    filtered_df = filtered_df[filtered_df["title"].str.contains(search_query, case=False, na=False)]
if selected_genre != "All":
    filtered_df = filtered_df[filtered_df["genres"].str.contains(selected_genre, case=False, na=False)]
filtered_df = filtered_df[(filtered_df["release_year"] >= year_bounds[0]) & (filtered_df["release_year"] <= year_bounds[1])]

# Sort data
if sort_by == "Most Popular":
    filtered_df = filtered_df.sort_values(by=["rating_count", "avg_rating"], ascending=[False, False])
elif sort_by == "Highest Rated":
    filtered_df = filtered_df[filtered_df["rating_count"] >= 5].sort_values(by=["avg_rating", "rating_count"], ascending=[False, False])
elif sort_by == "Newest":
    filtered_df = filtered_df.sort_values(by="release_year", ascending=False)
elif sort_by == "Oldest":
    filtered_df = filtered_df.sort_values(by="release_year", ascending=True)
elif sort_by == "Title (A-Z)":
    filtered_df = filtered_df.sort_values(by="title", ascending=True)

total_matches = len(filtered_df)
total_pages = max(1, (total_matches + PAGE_SIZE - 1) // PAGE_SIZE)

# Ensure page bounds
if st.session_state["browse_page_idx"] >= total_pages:
    st.session_state["browse_page_idx"] = 0

current_page = st.session_state["browse_page_idx"]
start_idx = current_page * PAGE_SIZE
page_movies = filtered_df.iloc[start_idx : start_idx + PAGE_SIZE]

# Result counter and pagination bar
col_meta, col_pag = st.columns([2, 1])
with col_meta:
    st.markdown(f"Found **{total_matches}** titles matching criteria. Showing page **{current_page + 1}** of **{total_pages}**.")
with col_pag:
    p_prev, p_info, p_next = st.columns([1, 1, 1])
    with p_prev:
        if st.button("◀ Prev", disabled=(current_page == 0), key="btn_prev_page", use_container_width=True):
            st.session_state["browse_page_idx"] -= 1
            st.rerun()
    with p_info:
        st.markdown(f"<p style='text-align: center; margin-top: 6px; color: #94a3b8;'>Page {current_page + 1}</p>", unsafe_allow_html=True)
    with p_next:
        if st.button("Next ▶", disabled=(current_page + 1 >= total_pages), key="btn_next_page", use_container_width=True):
            st.session_state["browse_page_idx"] += 1
            st.rerun()

st.markdown("---")

if page_movies.empty:
    st.info("No movies found. Try clearing or expanding your search and filters.")
else:
    grid_cols = st.columns(3)
    for idx, (_, row) in enumerate(page_movies.iterrows()):
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        avg_r = float(row["avg_rating"])
        count = int(row["rating_count"])
        
        user_r = user_ratings_map.get(mid)
        
        with grid_cols[idx % 3]:
            st.markdown(
                f"""
                <div class="movie-card">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 4px;">
                        <h4 class="movie-title">{title}</h4>
                        <span style="background: rgba(255,255,255,0.08); padding: 2px 7px; border-radius: 6px; font-size: 0.78rem; color: #cbd5e1; font-weight: 600;">
                            {year}
                        </span>
                    </div>
                    <div style="margin-bottom: 10px;">{render_genre_badges(genres)}</div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <span class="score-badge">★ {avg_r:.2f} <span style="font-size: 0.75rem; color: #a1a1aa; font-weight: normal;">({count} votes)</span></span>
                        <span style="font-size: 0.8rem; color: {'#34d399' if user_r else '#94a3b8'}; font-weight: 600;">
                            {'✓ Rated: ★ ' + str(user_r) if user_r else 'Not Rated'}
                        </span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            # Inline rating row
            if user_id:
                r_col1, r_col2 = st.columns([2, 1.2])
                with r_col1:
                    rate_selection = st.select_slider(
                        f"Rate {mid}",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        value=float(user_r) if user_r else 4.0,
                        format_func=lambda x: f"★ {int(x)}" if x.is_integer() else f"★ {x}",
                        key=f"browse_slider_{mid}",
                        label_visibility="collapsed"
                    )
                with r_col2:
                    btn_label = "Update" if user_r else "Rate ★"
                    if st.button(btn_label, key=f"browse_btn_{mid}", use_container_width=True, type="secondary"):
                        db.upsert_rating(user_id, mid, rate_selection)
                        st.toast(f"Saved {rate_selection} ★ for '{title}'!", icon="⭐")
                        st.rerun()
            else:
                st.caption("🔒 Sign in to rate this movie.")
