"""
app/pages/2_My_Ratings.py — Film Diary
Neon-forest Gen Z redesign: taste stats KPI tiles (lime/pink/lavender/mint),
diary list with film thumbnails, quick edit slider, and remove actions.
"""

import sys
from pathlib import Path
from collections import Counter

import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import db
from app.styles import load_css
from app.utils import init_session, render_sidebar, require_auth, get_cached_movies
from app.components import render_page_title, render_kpi_card, genre_pills, stars

st.set_page_config(page_title="Film Diary · FlixJournal", page_icon="★", layout="wide", initial_sidebar_state="expanded")
load_css()
init_session()
render_sidebar()
user = require_auth()

st.markdown(
    render_page_title("Film Diary", "Your personal rating archive & taste history."),
    unsafe_allow_html=True,
)

# ── Load ───────────────────────────────────────────────────────────────────────
ratings_df = db.get_user_ratings(user["user_id"])

if ratings_df.empty:
    st.markdown(
        '<div class="mrs-card" style="text-align:center;padding:52px 24px;margin-top:24px;">'
        '<div style="font-size:2.8rem;margin-bottom:12px;">🎬</div>'
        '<div style="font-family:var(--font-display);font-size:1.4rem;font-weight:700;color:var(--text);margin-bottom:8px;">No films in your diary yet!</div>'
        '<div style="font-size:0.9rem;color:var(--text-muted);">Head over to <b>Browse</b> to start rating movies and unlock recommendations.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.stop()

movies_df = get_cached_movies()
extra_cols = [c for c in ["poster_url", "avg_rating", "rating_count"] if c in movies_df.columns]
merged = (
    ratings_df
    .merge(movies_df[["movie_id"] + extra_cols], on="movie_id", how="left")
    .sort_values("rating_id", ascending=False)
    .reset_index(drop=True)
)

# Defensive check against column collisions
if "genres" not in merged.columns:
    merged["genres"] = merged.get("genres_x", merged.get("genres_y", ""))
if "title" not in merged.columns:
    merged["title"] = merged.get("title_x", merged.get("title_y", "Unknown"))
if "release_year" not in merged.columns:
    merged["release_year"] = merged.get("release_year_x", merged.get("release_year_y", 0))

# ── Taste stats ────────────────────────────────────────────────────────────────
n_rated = len(merged)
avg_r = round(float(merged["rating"].mean()), 2)
loved = len(merged[merged["rating"] >= 4.0])
gc = Counter(
    g.strip()
    for row in merged["genres"].dropna()
    for g in row.split("|")
    if g.strip() and g.strip() not in ("Unknown", "unknown")
)
top_genre = gc.most_common(1)[0][0] if gc else "—"

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(render_kpi_card("Films Rated", str(n_rated), accent="var(--lime)"), unsafe_allow_html=True)
with c2:
    st.markdown(render_kpi_card("Avg Rating", f"{avg_r:.1f}★", accent="var(--mint)"), unsafe_allow_html=True)
with c3:
    st.markdown(render_kpi_card("Loved (≥ 4★)", str(loved), accent="var(--pink)"), unsafe_allow_html=True)
with c4:
    st.markdown(render_kpi_card("Top Genre", top_genre, accent="var(--lavender)"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Filters ───────────────────────────────────────────────────────────────────
ff1, ff2, ff3 = st.columns([3, 2, 2])
with ff1:
    search_my = st.text_input("Search", placeholder="Filter diary by title...", label_visibility="collapsed")
with ff2:
    all_genres = sorted({g.strip() for r in merged["genres"].dropna() for g in r.split("|") if g.strip() and g.strip() != "Unknown"})
    genre_my = st.selectbox("Genre", ["All Genres"] + all_genres, label_visibility="collapsed")
with ff3:
    min_score = st.select_slider("Min", [0.0,0.5,1.0,1.5,2.0,2.5,3.0,3.5,4.0,4.5,5.0], value=0.0, label_visibility="collapsed")

view_df = merged.copy()
if search_my:
    view_df = view_df[view_df["title"].str.contains(search_my, case=False, na=False)]
if genre_my != "All Genres":
    view_df = view_df[view_df["genres"].str.contains(genre_my, case=False, na=False)]
view_df = view_df[view_df["rating"] >= min_score].reset_index(drop=True)

st.markdown(
    f'<p style="font-family:var(--font-mono);font-size:0.75rem;color:var(--text-muted);margin-bottom:14px;">'
    f'{len(view_df)} DIARY ENTRIES</p>',
    unsafe_allow_html=True,
)

# ── Diary list ─────────────────────────────────────────────────────────────────
for _, row in view_df.iterrows():
    mid   = int(row["movie_id"])
    title = str(row.get("title", "Unknown"))
    genres_str = str(row.get("genres", ""))
    year  = int(row.get("release_year", 0))
    my_r  = float(row["rating"])
    rid   = int(row["rating_id"])

    pills = genre_pills(genres_str)
    raw_purl = row.get("poster_url")
    p_url = str(raw_purl).strip() if (pd.notna(raw_purl) and str(raw_purl).strip() and str(raw_purl).strip() != "nan") else None

    if p_url:
        thumb_html = (
            f'<div class="mrs-rec-thumb" style="width:48px;height:70px;">'
            f'<img src="{p_url}" alt="{title}" loading="lazy" referrerpolicy="no-referrer" '
            f'onerror="this.remove();" /></div>'
        )
    else:
        thumb_html = (
            f'<div class="mrs-rec-thumb" style="width:48px;height:70px;display:flex;align-items:center;justify-content:center;background:rgba(182,255,59,0.08);">'
            f'<span style="font-size:1.2rem;opacity:0.4;">🎬</span></div>'
        )

    st.markdown(
        f'<div class="mrs-card" style="padding:16px 20px;margin-bottom:8px;">'
        f'<div style="display:flex;align-items:center;gap:16px;">'
        f'{thumb_html}'
        f'<div style="flex:1;min-width:0;">'
        f'<div style="font-family:var(--font-display);font-weight:700;font-size:1.05rem;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{title}</div>'
        f'<div style="font-family:var(--font-mono);font-size:0.72rem;color:var(--text-muted);margin:3px 0;">{year if year else ""}</div>'
        f'<div style="margin-top:4px;">{pills}</div>'
        f'</div>'
        f'<div style="flex-shrink:0;text-align:center;min-width:70px;">'
        f'<div style="font-size:1.05rem;color:var(--lime);">{stars(my_r)}</div>'
        f'<div style="font-family:var(--font-display);font-size:1.1rem;color:var(--lime);font-weight:800;">{my_r:.1f}</div>'
        f'</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # Edit / delete controls
    ec1, ec2, ec3 = st.columns([3, 1.2, 1])
    with ec2:
        new_r = st.select_slider(
            "Edit rating",
            options=[0.5,1.0,1.5,2.0,2.5,3.0,3.5,4.0,4.5,5.0],
            value=my_r,
            key=f"ed_{rid}",
            label_visibility="collapsed",
        )
        if new_r != my_r:
            db.upsert_rating(user["user_id"], mid, new_r)
            st.toast(f"Updated to {new_r}★", icon="✨")
            st.rerun()
    with ec3:
        if st.button("Remove", key=f"rm_{rid}", use_container_width=True):
            db.delete_rating(user["user_id"], mid)
            st.toast(f"Removed '{title}'", icon="🗑️")
            st.rerun()
