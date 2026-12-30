"""
app/main.py — Home / Login / Register / Onboarding
Neon-forest Gen Z redesign:
Split-screen hero layout, high-contrast neon lime CTA,
animated mesh backdrop, floating sticker badges, and marquee ticker.
"""

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db, auth
from app.styles import load_css
from app.utils import init_session, render_sidebar, get_cached_movies
from app.components import (
    render_page_title,
    render_kpi_card,
    render_movie_card,
    render_sticker,
    render_marquee,
)

st.set_page_config(
    page_title="FlixJournal",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session()
load_css()
render_sidebar()

# ─────────────────────────────────────────────────────────────────────────────
# LOGGED-IN DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
user = st.session_state.get("user")
if user:
    st.markdown(
        render_page_title("Mission Control", "Your personal cinema universe · Live taste profile"),
        unsafe_allow_html=True,
    )

    # Hero
    st.markdown(
        f'<div class="mrs-hero">'
        f'<div class="mrs-hero-eyebrow">✦ LIVE TASTE PROFILE</div>'
        f'<div class="mrs-hero-title">Welcome back, {user["username"]}!</div>'
        f'<div class="mrs-hero-sub">Explore 10,000+ films through 2026, record your cinema diary, and let the hybrid collaborative filtering engine serve your next movie obsession.</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Scrolling ticker
    st.markdown(render_marquee(), unsafe_allow_html=True)

    # KPI row
    user_ratings = db.get_user_ratings(user["user_id"])
    n_rated = len(user_ratings)
    avg_r = round(float(user_ratings["rating"].mean()), 2) if n_rated else 0.0
    min_r = config.MIN_RATINGS_FOR_PERSONALIZATION
    ready = n_rated >= min_r
    movies_df = get_cached_movies()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(render_kpi_card("Films Rated", str(n_rated), accent="var(--lime)"), unsafe_allow_html=True)
    with c2:
        st.markdown(render_kpi_card("Avg Rating", f"{avg_r:.1f}★", accent="var(--mint)"), unsafe_allow_html=True)
    with c3:
        status = "✦ Calibrated" if ready else f"{n_rated}/{min_r}"
        color = "var(--lime)" if ready else "var(--pink)"
        st.markdown(render_kpi_card("CF Status", status, accent=color), unsafe_allow_html=True)
    with c4:
        st.markdown(render_kpi_card("In Catalogue", f"{len(movies_df):,}", accent="var(--lavender)"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown(
        '<p style="font-family:var(--font-mono);font-size:0.75rem;font-weight:700;letter-spacing:0.14em;'
        'text-transform:uppercase;color:var(--lime);margin-bottom:12px;">Quick Jump ⚡</p>',
        unsafe_allow_html=True,
    )
    n1, n2, n3, n4 = st.columns(4)
    with n1:
        if st.button("Browse Films 🍿", use_container_width=True):
            st.switch_page("pages/1_Browse.py")
    with n2:
        if st.button("Film Diary 📓", use_container_width=True):
            st.switch_page("pages/2_My_Ratings.py")
    with n3:
        if st.button("Tonight's Picks ✨", use_container_width=True, type="primary"):
            st.switch_page("pages/3_Recommendations.py")
    with n4:
        if st.button("Model Comparison 📊", use_container_width=True):
            st.switch_page("pages/4_Model_Comparison.py")

    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("Explore how the 3 recommendation algorithms work", expanded=False):
        ea, eb, ec = st.columns(3)
        infos = [
            ("var(--lime)", "SVD (Matrix Factorisation)", "Decomposes the sparse rating matrix into latent user & film preference vectors. Learns hidden tastes (RMSE ≈ 0.93)."),
            ("var(--pink)", "Item-Based CF (Cosine)", "Calculates cosine similarity across co-rating vectors. Recommends hidden gems most mathematically similar to your favourites."),
            ("var(--lavender)", "User-Based CF (Pearson)", "Computes Pearson correlation between your ratings and other cinephiles. Aggregates predictions from your taste twins."),
        ]
        for col, (color, name, desc) in zip([ea, eb, ec], infos):
            with col:
                st.markdown(
                    f'<div class="mrs-card" style="border-color:{color}44;">'
                    f'<div style="font-family:var(--font-display);font-size:1.05rem;font-weight:800;color:{color};margin-bottom:8px;">{name}</div>'
                    f'<div style="font-size:0.85rem;color:var(--text-muted);line-height:1.6;">{desc}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# AUTH — not logged in (Rebuilt Split-Screen Layout)
# ─────────────────────────────────────────────────────────────────────────────

reg_step = st.session_state.get("reg_step", 1)

# If in onboarding step 2 (rating 5 films), give user a spacious layout
if reg_step == 2:
    st.markdown(
        render_page_title("Calibrate Your Taste DNA", "Rate at least 5 films to unlock personalized collaborative filtering."),
        unsafe_allow_html=True,
    )
    reg_user = st.session_state.get("reg_user", {})
    all_movies = get_cached_movies()
    sig_ids = [2001, 2002, 2003, 2004, 2005, 955, 2006, 2007, 2008, 2009, 2010]
    sig_df = all_movies[all_movies["movie_id"].isin(sig_ids)].copy()
    if not sig_df.empty:
        sig_df["order"] = sig_df["movie_id"].map(lambda x: sig_ids.index(x) if x in sig_ids else 999)
        seed = sig_df.sort_values("order").drop(columns=["order"]).reset_index(drop=True)
    else:
        seed = all_movies.head(12).reset_index(drop=True)

    if "onboard_ratings" not in st.session_state:
        st.session_state["onboard_ratings"] = {}
    onboard_ratings = st.session_state["onboard_ratings"]

    COLS = 4
    for chunk_start in range(0, len(seed), COLS):
        chunk = seed.iloc[chunk_start:chunk_start + COLS]
        cols = st.columns(COLS)
        for col_w, (_, row) in zip(cols, chunk.iterrows()):
            mid = int(row["movie_id"])
            cur_r = onboard_ratings.get(mid)
            with col_w:
                st.markdown(render_movie_card(row, user_rating=cur_r), unsafe_allow_html=True)
                star_idx = int(cur_r - 1) if (cur_r and cur_r >= 1.0) else None
                star_val = st.feedback("stars", key=f"ob_{mid}", default=star_idx)
                if star_val is not None:
                    new_r = float(star_val + 1)
                    if onboard_ratings.get(mid) != new_r:
                        onboard_ratings[mid] = new_r

    rated_count = len(onboard_ratings)
    needed = max(0, config.MIN_RATINGS_FOR_PERSONALIZATION - rated_count)
    if needed > 0:
        st.info(f"✨ Rated {rated_count} of 5 required films. Rate {needed} more to calibrate your taste model.")
    else:
        st.success(f"🎉 Perfect taste! You've rated {rated_count} films. Ready to unlock recommendations!")

    st.markdown("<br>", unsafe_allow_html=True)
    sk, sd = st.columns(2)
    with sk:
        if st.button("Skip for now", use_container_width=True, key="reg_skip"):
            st.session_state["reg_step"] = 3
            st.rerun()
    with sd:
        can_proceed = needed == 0
        btn_type = "primary" if can_proceed else "secondary"
        if st.button("Save & Enter Screening Room →", use_container_width=True, key="reg_s2", type=btn_type):
            uid = reg_user.get("user_id")
            if uid:
                for movie_id, rating in onboard_ratings.items():
                    db.upsert_rating(uid, movie_id, rating)
            st.session_state["reg_step"] = 3
            st.rerun()

elif reg_step == 3:
    # Registration Complete Step
    reg_user = st.session_state.get("reg_user", {})
    st.markdown(
        '<div style="text-align:center;padding:48px 20px;">'
        '<div style="font-size:3rem;margin-bottom:12px;">🍿</div>'
        '<div style="font-family:var(--font-display);font-size:2rem;font-weight:800;color:var(--lime);margin-bottom:8px;">Taste Profile Locked In!</div>'
        '<div style="font-size:1rem;color:var(--text-muted);max-width:440px;margin:0 auto 24px;">Your account is set up and your taste profile is active. Welcome to FlixJournal.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    _, c_center, _ = st.columns([1, 1.2, 1])
    with c_center:
        if st.button("Enter Screening Room →", use_container_width=True, key="reg_done", type="primary"):
            st.session_state["user"] = reg_user
            st.session_state["reg_step"] = 1
            st.session_state["reg_user"] = None
            st.rerun()

else:
    # Rebuilt Split-Screen Layout: Left Hero + Right Auth Box
    col_hero, col_auth = st.columns([1.15, 1], gap="large")

    with col_hero:
        # Stickers
        st.markdown(
            f'<div style="margin-bottom:16px;">'
            f'{render_sticker("AI PICKS ✨", "lime")}'
            f'{render_sticker("NO BORING MOVIES 🔥", "pink")}'
            f'{render_sticker("FILM DIARY 🎬", "lavender")}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Huge Gen Z display headline
        st.markdown(
            '<div style="font-family:var(--font-display);font-size:clamp(2.4rem, 4.5vw, 4rem);font-weight:800;line-height:1.06;letter-spacing:-0.03em;color:var(--text);margin-bottom:16px;">'
            'Your taste.<br><span class="mrs-gradient-text">Zero filter.</span><br>Pure cinema.'
            '</div>'
            '<div style="font-size:1.05rem;color:var(--text-muted);line-height:1.65;margin-bottom:24px;max-width:520px;">'
            "Stop scrolling endless streaming apps. FlixJournal maps your personal taste vector using collaborative filtering and matrix factorisation. Rate 5 films and discover cinema you'll actually obsess over."
            '</div>',
            unsafe_allow_html=True,
        )

        # Marquee Ticker
        st.markdown(render_marquee(), unsafe_allow_html=True)

        # Highlights row
        st.markdown(
            '<div style="display:flex;gap:18px;margin-top:14px;flex-wrap:wrap;">'
            '<div style="display:flex;align-items:center;gap:8px;"><span style="font-size:1.1rem;color:var(--lime);">⚡</span><span style="font-family:var(--font-mono);font-size:0.75rem;color:var(--text-muted);">SVD + CF ENGINES</span></div>'
            '<div style="display:flex;align-items:center;gap:8px;"><span style="font-size:1.1rem;color:var(--mint);">🎯</span><span style="font-family:var(--font-mono);font-size:0.75rem;color:var(--text-muted);">60-SEC ONBOARDING</span></div>'
            '<div style="display:flex;align-items:center;gap:8px;"><span style="font-size:1.1rem;color:var(--pink);">🍿</span><span style="font-family:var(--font-mono);font-size:0.75rem;color:var(--text-muted);">1,600+ VERIFIED FILMS</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

    with col_auth:
        # Tabs for Sign In & Create Account (NO empty outer div bug!)
        tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

        # ── SIGN IN ────────────────────────────────────────────────────────────
        with tab_login:
            st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)
            username_in = st.text_input("Username", placeholder="your username", key="li_user")
            password_in = st.text_input("Password", type="password", placeholder="••••••••", key="li_pass")
            st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
            if st.button("Sign In →", use_container_width=True, key="li_btn", type="primary"):
                if not username_in or not password_in:
                    st.error("Please enter both username and password.")
                else:
                    row = db.get_user(username_in)
                    if row and auth.verify_password(password_in, row["password_hash"]):
                        st.session_state["user"] = dict(row)
                        st.rerun()
                    else:
                        st.error("Incorrect username or password.")

        # ── CREATE ACCOUNT ─────────────────────────────────────────────────────
        with tab_register:
            st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)
            new_user = st.text_input("Choose Username", placeholder="e.g. cinephile", key="reg_u")
            new_pass = st.text_input("Password", type="password", placeholder="••••••••", key="reg_p")
            new_pass2 = st.text_input("Confirm Password", type="password", placeholder="••••••••", key="reg_p2")
            st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
            if st.button("Create Account & Rate Films →", use_container_width=True, key="reg_s1", type="primary"):
                if not new_user or not new_pass:
                    st.error("Username and password are required.")
                elif new_pass != new_pass2:
                    st.error("Passwords do not match.")
                elif len(new_pass) < 4:
                    st.error("Password must be at least 4 characters.")
                elif db.get_user(new_user):
                    st.error("That username is already taken.")
                else:
                    h = auth.hash_password(new_pass)
                    uid = db.add_user(new_user, h)
                    if uid:
                        st.session_state["reg_user"] = {"user_id": uid, "username": new_user, "password_hash": h}
                        st.session_state["reg_step"] = 2
                        st.rerun()
                    else:
                        st.error("Could not create account. Please try again.")

# Subtle footer
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown(
    '<div style="text-align:center;font-family:var(--font-mono);font-size:0.68rem;color:rgba(159,179,166,0.4);'
    'letter-spacing:0.14em;text-transform:uppercase;">FlixJournal · Collaborative Filtering RecSys · MovieLens 100K</div>',
    unsafe_allow_html=True,
)
