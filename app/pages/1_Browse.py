"""
Browse Movies page (app/pages/1_Browse.py).
Allows searching and filtering movies by title, genre, and release year.
Displays average ratings, rating count, and provides interactive 1-5 rating widgets
that persist instantly to SQLite.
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
from app.utils import init_session, render_sidebar

st.set_page_config(page_title="Browse Movies", page_icon="🔍", layout="wide")
init_session()
render_sidebar()

st.title("🔍 Browse Movie Catalog")
st.caption("Search, filter, and rate movies in the database.")

user = st.session_state.get("user")
user_id = user["user_id"] if user else None

# User's existing ratings for showing current rating state
user_ratings_map = {}
if user_id:
    user_ratings_df = db.get_user_ratings(user_id)
    if not user_ratings_df.empty:
        user_ratings_map = dict(zip(user_ratings_df["movie_id"], user_ratings_df["rating"]))

# Search and filter controls
with st.expander("🔎 Search & Filter Options", expanded=True):
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search_title = st.text_input("Search by Movie Title:", placeholder="e.g. Toy Story, Star Wars...").strip()
    with col2:
        available_genres = ["All"] + [g for g in GENRE_NAMES if g != "unknown"]
        selected_genre = st.selectbox("Filter by Genre:", available_genres)
    with col3:
        year_range = st.slider("Release Year Range:", min_value=1920, max_value=1998, value=(1920, 1998))

# Pagination state
if "browse_page" not in st.session_state:
    st.session_state["browse_page"] = 0

PAGE_SIZE = 12
offset = st.session_state["browse_page"] * PAGE_SIZE

movies_df = db.search_movies(
    title=search_title if search_title else None,
    genre=selected_genre if selected_genre != "All" else None,
    year_min=year_range[0],
    year_max=year_range[1],
    limit=PAGE_SIZE,
    offset=offset
)

# Total count for pagination
conn = db.get_connection()
count_query = "SELECT COUNT(*) FROM movies m WHERE 1=1"
count_params = []
if search_title:
    count_query += " AND m.title LIKE ?"
    count_params.append(f"%{search_title}%")
if selected_genre != "All":
    count_query += " AND m.genres LIKE ?"
    count_params.append(f"%{selected_genre}%")
count_query += " AND m.release_year >= ? AND m.release_year <= ?"
count_params.extend([year_range[0], year_range[1]])
total_results = conn.execute(count_query, count_params).fetchone()[0]
conn.close()

total_pages = max(1, (total_results + PAGE_SIZE - 1) // PAGE_SIZE)
current_page_idx = st.session_state["browse_page"] + 1

st.markdown(f"Found **{total_results}** movies. Showing page **{current_page_idx}** of **{total_pages}**.")

# Pagination buttons
col_prev, col_spacer, col_next = st.columns([1, 8, 1])
with col_prev:
    if st.button("⬅️ Previous", disabled=(st.session_state["browse_page"] == 0)):
        st.session_state["browse_page"] -= 1
        st.rerun()
with col_next:
    if st.button("Next ➡️", disabled=(current_page_idx >= total_pages)):
        st.session_state["browse_page"] += 1
        st.rerun()

st.markdown("---")

if movies_df.empty:
    st.info("No movies found matching your query. Try broadening your search or filters.")
else:
    # Render movie cards in a 3-column grid
    cols = st.columns(3)
    for idx, row in movies_df.iterrows():
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        avg_rating = float(row["avg_rating"])
        count = int(row["rating_count"])
        
        current_rating = user_ratings_map.get(mid)
        
        with cols[idx % 3]:
            st.markdown(
                f"""
                <div style="border: 1px solid #444; border-radius: 8px; padding: 12px; margin-bottom: 12px; background-color: rgba(255,255,255,0.03);">
                    <h4 style="margin-bottom: 4px; font-size: 1.1rem;">{title}</h4>
                    <p style="color: #888; font-size: 0.85rem; margin-bottom: 6px;">📅 {year} &nbsp;|&nbsp; 🏷️ {genres}</p>
                    <p style="font-size: 0.95rem; margin-bottom: 8px;">
                        ⭐ <b>{avg_rating:.2f}</b> / 5.0 <span style="color: #777;">({count} ratings)</span>
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Rating widget
            if user_id:
                has_rated = current_rating is not None
                status_text = f"Your Rating: {current_rating} ⭐" if has_rated else "Not rated yet"
                st.caption(status_text)
                
                c_star, c_btn = st.columns([2, 1])
                with c_star:
                    new_val = st.selectbox(
                        "Rate",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        index=int(current_rating - 1) if has_rated else 4,
                        key=f"select_rate_{mid}",
                        label_visibility="collapsed"
                    )
                with c_btn:
                    if st.button("Rate ⭐", key=f"btn_rate_{mid}", use_container_width=True):
                        db.upsert_rating(user_id, mid, new_val)
                        st.toast(f"Saved {new_val} ⭐ for '{title}'!", icon="✅")
                        st.rerun()
            else:
                st.caption("🔒 Log in to rate this movie.")
