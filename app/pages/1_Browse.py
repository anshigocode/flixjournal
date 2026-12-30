"""
app/pages/1_Browse.py — Browse & Search Films
Neon-forest Gen Z redesign: expressive filter bar, neon lime hover cards,
real-time star rating feedback, pagination controls.
"""

import sys
from pathlib import Path

import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import db
from app.styles import load_css
from app.utils import init_session, render_sidebar, require_auth, get_cached_movies
from app.components import render_movie_card, render_page_title, render_sticker

st.set_page_config(page_title="Browse · FlixJournal", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")
load_css()
init_session()
render_sidebar()
user = require_auth()

# ── Load data ─────────────────────────────────────────────────────────────────
movies_df = get_cached_movies()

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    render_page_title("Browse Catalogue", f"Filter, explore, and rate from {len(movies_df):,} verified films through 2026."),
    unsafe_allow_html=True,
)

user_rated_map: dict[int, float] = {}
if user:
    ur = db.get_user_ratings(user["user_id"])
    if not ur.empty:
        user_rated_map = dict(zip(ur["movie_id"].astype(int), ur["rating"].astype(float)))

# ── Filters ───────────────────────────────────────────────────────────────────
fc1, fc2, fc3, fc4 = st.columns([3, 2, 2, 2])
with fc1:
    search_q = st.text_input("Search", placeholder="Search titles...", label_visibility="collapsed")
with fc2:
    all_genres = sorted({g.strip() for gs in movies_df["genres"].dropna() for g in gs.split("|") if g.strip() and g.strip() != "Unknown"})
    genre_filter = st.selectbox("Genre", ["All Genres"] + all_genres, label_visibility="collapsed")
with fc3:
    years = sorted(movies_df["release_year"].dropna().astype(int).unique())
    year_min, year_max = (int(min(years)), int(max(years))) if years else (1920, 2024)
    year_from, year_to = st.select_slider(
        "Year",
        options=list(range(year_min, year_max + 1)),
        value=(year_min, year_max),
        label_visibility="collapsed",
    )
with fc4:
    sort_by = st.selectbox("Sort", ["Most Rated", "Top Rated", "Newest", "Oldest", "A–Z"], label_visibility="collapsed")

st.markdown('<hr/>', unsafe_allow_html=True)

# ── Apply filters ─────────────────────────────────────────────────────────────
df = movies_df.copy()
if search_q:
    df = df[df["title"].str.contains(search_q, case=False, na=False)]
if genre_filter != "All Genres":
    df = df[df["genres"].str.contains(genre_filter, case=False, na=False)]
df = df[(df["release_year"] >= year_from) & (df["release_year"] <= year_to)]

sort_map = {
    "Most Rated": ("rating_count", False),
    "Top Rated":  ("avg_rating", False),
    "Newest":     ("release_year", False),
    "Oldest":     ("release_year", True),
    "A–Z":        ("title", True),
}
sc, sa = sort_map[sort_by]
df = df.sort_values(sc, ascending=sa).reset_index(drop=True)

# ── Pagination ────────────────────────────────────────────────────────────────
PAGE_SIZE = 24
total = len(df)
n_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)

if "browse_page" not in st.session_state:
    st.session_state["browse_page"] = 0
filter_key = f"{search_q}|{genre_filter}|{year_from}|{year_to}|{sort_by}"
if st.session_state.get("_bf_key") != filter_key:
    st.session_state["browse_page"] = 0
    st.session_state["_bf_key"] = filter_key

page_idx = st.session_state["browse_page"]
page_df = df.iloc[page_idx * PAGE_SIZE:(page_idx + 1) * PAGE_SIZE]

st.markdown(
    f'<div style="font-family:var(--font-mono);font-size:0.75rem;color:var(--text-muted);margin-bottom:18px;">'
    f'SHOWING <b style="color:var(--lime)">{len(page_df)}</b> OF '
    f'<b style="color:var(--text)">{total}</b> FILMS — PAGE {page_idx+1} OF {n_pages}</div>',
    unsafe_allow_html=True,
)

# ── Poster grid ───────────────────────────────────────────────────────────────
COLS = 4
for chunk_start in range(0, len(page_df), COLS):
    chunk = page_df.iloc[chunk_start:chunk_start + COLS]
    cols = st.columns(COLS)
    for col_widget, (_, row) in zip(cols, chunk.iterrows()):
        mid = int(row["movie_id"])
        user_r = user_rated_map.get(mid)
        with col_widget:
            # Poster HTML tile
            st.markdown(render_movie_card(row, user_rating=user_r), unsafe_allow_html=True)

            # Star Rating widget in glowing neon lime
            star_default = int(user_r - 1) if (user_r and user_r >= 1.0) else None
            star_val = st.feedback("stars", key=f"br_{mid}", default=star_default)
            if star_val is not None:
                new_val = float(star_val + 1)
                if new_val != user_r and user:
                    db.upsert_rating(user["user_id"], mid, new_val)
                    user_rated_map[mid] = new_val
                    st.toast(f"Rated **{row['title']}** — {new_val}★", icon="✨")

# ── Pagination controls ───────────────────────────────────────────────────────
if n_pages > 1:
    st.markdown("<br>", unsafe_allow_html=True)
    pn1, pn2, pn3 = st.columns([1, 2, 1])
    with pn1:
        if page_idx > 0 and st.button("← Previous", use_container_width=True, key="br_prev"):
            st.session_state["browse_page"] -= 1
            st.rerun()
    with pn2:
        st.markdown(
            f'<div style="text-align:center;padding:10px;font-family:var(--font-mono);font-size:0.8rem;color:var(--text-muted);">'
            f'PAGE <b style="color:var(--lime)">{page_idx+1}</b> OF {n_pages}</div>',
            unsafe_allow_html=True,
        )
    with pn3:
        if page_idx < n_pages - 1 and st.button("Next →", use_container_width=True, key="br_next"):
            st.session_state["browse_page"] += 1
            st.rerun()
