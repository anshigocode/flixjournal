"""
app/pages/3_Recommendations.py — Tonight's Picks
Neon-forest Gen Z redesign: expressive header, segmented model selector,
neon score rings, shimmer skeleton, and instant star rating.
"""

import sys
from pathlib import Path
import time

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db
from app.styles import load_css
from app.utils import init_session, render_sidebar, require_auth, get_recommender_service, get_cached_movies
from app.components import render_rec_card, render_page_title, render_sticker, skeleton

st.set_page_config(page_title="Tonight's Picks · FlixJournal", page_icon="✨", layout="wide", initial_sidebar_state="expanded")
load_css()
init_session()
render_sidebar()
user = require_auth()

st.markdown(
    render_page_title("Tonight's Picks", "AI recommendations calibrated to your personal film DNA."),
    unsafe_allow_html=True,
)

# ── Cold-start check ───────────────────────────────────────────────────────────
user_ratings_df = db.get_user_ratings(user["user_id"])
n_rated = len(user_ratings_df)
is_cold = n_rated < config.MIN_RATINGS_FOR_PERSONALIZATION

if is_cold:
    needed = config.MIN_RATINGS_FOR_PERSONALIZATION - n_rated
    st.markdown(
        f'<div class="mrs-card" style="padding:16px 20px;margin-bottom:20px;display:flex;align-items:center;gap:14px;border-color:rgba(255,92,168,0.3);">'
        f'<span style="font-size:1.8rem;">🔥</span>'
        f'<div><div style="font-family:var(--font-display);font-weight:700;color:var(--pink);font-size:1.05rem;">Popular Picks Fallback Mode</div>'
        f'<div style="font-size:0.85rem;color:var(--text-muted);margin-top:2px;">Rate <b style="color:var(--lime);">{needed} more</b> film(s) in Browse or Diary to unlock personalized matrix factorisation.</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

# ── Controls ──────────────────────────────────────────────────────────────────
ctrl1, ctrl2, ctrl3 = st.columns([2, 2, 2])

with ctrl1:
    st.markdown(
        '<div style="font-family:var(--font-mono);font-size:0.72rem;font-weight:700;letter-spacing:0.12em;'
        'text-transform:uppercase;color:var(--lime);margin-bottom:8px;">ALGORITHM ENGINE</div>',
        unsafe_allow_html=True,
    )
    MODEL_OPTIONS = {
        "Hybrid (CF + Content) ⚡": "hybrid",
        "SVD (Best Accuracy) 🎯":   "svd",
        "Item-Based CF ⚡":          "item_based",
        "User-Based CF 👥":          "user_based",
    }
    model_label = st.radio("Model", list(MODEL_OPTIONS.keys()), index=0,
                            label_visibility="collapsed", key="rec_model")
    model_name = MODEL_OPTIONS[model_label]

with ctrl2:
    st.markdown(
        '<div style="font-family:var(--font-mono);font-size:0.72rem;font-weight:700;letter-spacing:0.12em;'
        'text-transform:uppercase;color:var(--lime);margin-bottom:8px;">TOP PICKS COUNT</div>',
        unsafe_allow_html=True,
    )
    top_n = st.slider("Top N", 5, 30, 10, 1, label_visibility="collapsed", key="rec_topn")
    boost_recent = st.checkbox("Boost 2024–2026 releases 🚀", value=False, key="rec_boost")

with ctrl3:
    st.markdown(
        '<div style="font-family:var(--font-mono);font-size:0.72rem;font-weight:700;letter-spacing:0.12em;'
        'text-transform:uppercase;color:var(--lime);margin-bottom:8px;">GENRE FILTER</div>',
        unsafe_allow_html=True,
    )
    all_movies = get_cached_movies()
    all_genres = sorted({g.strip() for gs in all_movies["genres"].dropna() for g in gs.split("|") if g.strip() and g.strip() != "Unknown"})
    genre_filter = st.selectbox("Genre", ["Any Genre"] + all_genres,
                                 label_visibility="collapsed", key="rec_genre")
    genre_arg = None if genre_filter == "Any Genre" else genre_filter

st.markdown('<hr/>', unsafe_allow_html=True)

# ── Model info badge ──────────────────────────────────────────────────────────
_MODEL_INFO = {
    "hybrid":     ("var(--lime)",     "Hybrid CF + Content Engine",      "Blends collaborative filtering with TF-IDF over synopsis, genres, keywords, cast, and director. Ideal for new 2024–2026 releases."),
    "svd":        ("var(--lavender)", "SVD Latent Matrix Factorisation", "Surprise SVD decomposition. Learns 100 latent user and film preference dimensions. Lowest RMSE ≈ 0.93."),
    "item_based": ("var(--pink)",     "Item-Item Cosine Similarity",     "Cosine similarity over movie co-rating vectors. Recommends films aligned with your highest rated titles."),
    "user_based": ("#38bdf8",         "User-User Pearson Correlation",   "Finds cinephiles with mathematically closest rating patterns and aggregates their recommendations."),
}
m_color, m_name, m_desc = _MODEL_INFO.get(model_name, _MODEL_INFO["hybrid"])
st.markdown(
    f'<div class="mrs-card" style="border-left:3px solid {m_color};padding:14px 18px;margin-bottom:20px;">'
    f'<div style="font-family:var(--font-display);font-size:0.98rem;font-weight:800;color:{m_color};margin-bottom:4px;">{m_name}</div>'
    f'<div style="font-size:0.85rem;color:var(--text-muted);line-height:1.5;">{m_desc}</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# ── Generate button + recommendations ─────────────────────────────────────────
if st.button("Generate Recommendations ✨", type="primary", key="gen_btn"):
    st.session_state["_rec_trigger"] = True
    st.session_state["_rec_model"] = model_name
    st.session_state["_rec_n"] = top_n
    st.session_state["_rec_genre"] = genre_arg
    st.session_state["_rec_boost"] = boost_recent

if st.session_state.get("_rec_trigger", False):
    cached_model  = st.session_state.get("_rec_model", model_name)
    cached_n      = st.session_state.get("_rec_n", top_n)
    cached_genre  = st.session_state.get("_rec_genre", genre_arg)
    cached_boost  = st.session_state.get("_rec_boost", False)

    # Shimmer skeleton placeholder while computing
    skel_slot = st.empty()
    skel_slot.markdown(
        skeleton("72px", 1.0) + skeleton("72px", 0.7) + skeleton("72px", 0.4),
        unsafe_allow_html=True,
    )

    t0 = time.perf_counter()
    svc = get_recommender_service()
    fallback_flag = is_cold
    status_msg = ""
    try:
        res = svc.get_recommendations(
            user_id=user["user_id"],
            model_name=cached_model,
            n=cached_n,
            genre=cached_genre,
            genre_filter=cached_genre,
            boost_recent=cached_boost,
        )
        if isinstance(res, tuple):
            recs, fallback_flag, status_msg = res
        else:
            recs = res
        latency_ms = int((time.perf_counter() - t0) * 1000)
        err = None
    except Exception as e:
        recs = None
        err = str(e)
        latency_ms = 0

    skel_slot.empty()

    if err:
        st.error(f"Recommendation engine error: {err}")
        st.stop()

    if recs is None or recs.empty:
        st.markdown(
            '<div class="mrs-card" style="text-align:center;padding:48px;">'
            '<div style="font-size:2.2rem;margin-bottom:12px;">🍿</div>'
            '<div style="font-family:var(--font-display);color:var(--text);font-size:1.2rem;font-weight:700;margin-bottom:6px;">No matches found</div>'
            '<div style="font-size:0.85rem;color:var(--text-muted);">Try changing the genre filter or switch to another algorithm engine.</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.stop()

    # ── Results header ──────────────────────────────────────────────────────────
    fallback_flag = fallback_flag or is_cold
    pill_html = "&nbsp;<span class='mrs-sticker sticker-pink' style='font-size:0.6rem;padding:2px 8px;'>POPULAR PICKS</span>" if fallback_flag else ""
    st.markdown(
        f'<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;">'
        f'<div style="font-family:var(--font-display);font-size:1.15rem;font-weight:800;color:var(--text);">'
        f'{len(recs)} Recommendations for You{pill_html}</div>'
        f'<div style="font-family:var(--font-mono);font-size:0.75rem;color:var(--lime);">⚡ {latency_ms}ms LATENCY</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── Rec rows ────────────────────────────────────────────────────────────────
    for rank, (_, row) in enumerate(recs.iterrows(), start=1):
        st.markdown(
            render_rec_card(rank, row, is_fallback=fallback_flag, model_name=cached_model),
            unsafe_allow_html=True,
        )
        # Rate in-place with stars
        mid = int(row.get("movie_id", 0))
        existing = user_ratings_df[user_ratings_df["movie_id"] == mid]["rating"].values
        default_r = float(existing[0]) if len(existing) > 0 else 0.0
        star_idx = int(default_r - 1) if default_r >= 1.0 else None
        star_val = st.feedback("stars", key=f"rr_{mid}", default=star_idx)
        if star_val is not None:
            new_r = float(star_val + 1)
            if new_r != default_r and user:
                db.upsert_rating(user["user_id"], mid, new_r)
                st.toast(f"Rated **{row['title']}** — {new_r}★", icon="✨")
else:
    st.markdown(
        '<div style="min-height:180px;display:flex;align-items:center;justify-content:center;'
        'color:var(--text-muted);font-size:0.92rem;font-family:var(--font-mono);text-align:center;">'
        '✦ Tap "Generate Recommendations ✨" above to compute your taste matches ✦</div>',
        unsafe_allow_html=True,
    )
