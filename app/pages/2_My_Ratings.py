"""
My Ratings page (app/pages/2_My_Ratings.py).
Displays the user's complete rating history with inline edit and delete capabilities.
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
from app.utils import init_session, render_sidebar, require_auth

st.set_page_config(page_title="My Ratings", page_icon="⭐", layout="wide")
init_session()
render_sidebar()

user = require_auth()
user_id = user["user_id"]
username = user["username"]

st.title(f"⭐ Rating History: {username}")
st.caption("Review, edit, or delete your previous movie ratings.")

ratings_df = db.get_user_ratings(user_id)

if ratings_df.empty:
    st.info("You haven't rated any movies yet! Head over to **Browse Movies** or the **Home** onboarding to start rating.")
else:
    # Top stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Movies Rated", len(ratings_df))
    with col2:
        mean_rating = round(float(ratings_df["rating"].mean()), 2)
        st.metric("Your Average Rating", f"{mean_rating} ⭐")
    with col3:
        top_rated = ratings_df.sort_values("rating", ascending=False).iloc[0]["title"]
        st.metric("Highest Rated Pick", top_rated)

    st.markdown("---")
    
    # Rating distribution chart
    st.subheader("📊 Your Rating Distribution")
    rating_counts = ratings_df["rating"].value_counts().reset_index()
    rating_counts.columns = ["Rating", "Count"]
    rating_counts["Rating"] = rating_counts["Rating"].astype(str) + " ⭐"
    
    chart = alt.Chart(rating_counts).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color="#4F8BF9").encode(
        x=alt.X("Rating:N", sort=["1.0 ⭐", "2.0 ⭐", "3.0 ⭐", "4.0 ⭐", "5.0 ⭐"], title="Rating Score"),
        y=alt.Y("Count:Q", title="Number of Movies"),
        tooltip=["Rating", "Count"]
    ).properties(height=220)
    st.altair_chart(chart, use_container_width=True)

    st.markdown("---")
    st.subheader("🎬 Your Rated Movies List")

    # Search inside user's ratings
    filter_text = st.text_input("Filter your rated movies by title:", "").strip().lower()
    displayed_df = ratings_df
    if filter_text:
        displayed_df = ratings_df[ratings_df["title"].str.lower().str.contains(filter_text)]

    st.caption(f"Showing {len(displayed_df)} of {len(ratings_df)} movies.")

    for idx, row in displayed_df.iterrows():
        mid = int(row["movie_id"])
        title = row["title"]
        genres = row["genres"]
        year = int(row["release_year"])
        current_r = float(row["rating"])
        timestamp = str(row["timestamp"])

        with st.container():
            col_info, col_edit, col_del = st.columns([5, 3, 2])
            
            with col_info:
                st.markdown(f"**{title}** ({year})")
                st.caption(f"Genres: `{genres}` | Rated: `{timestamp[:19]}`")

            with col_edit:
                c_sel, c_upd = st.columns([2, 2])
                with c_sel:
                    new_rating = st.selectbox(
                        "Edit Rating",
                        options=[1.0, 2.0, 3.0, 4.0, 5.0],
                        index=int(current_r - 1),
                        key=f"edit_val_{mid}",
                        label_visibility="collapsed"
                    )
                with c_upd:
                    if st.button("Update ✏️", key=f"btn_update_{mid}"):
                        db.upsert_rating(user_id, mid, new_rating)
                        st.toast(f"Updated '{title}' to {new_rating} ⭐", icon="✅")
                        st.rerun()

            with col_del:
                if st.button("Delete 🗑️", key=f"btn_delete_{mid}", type="secondary"):
                    db.delete_rating(user_id, mid)
                    st.toast(f"Deleted rating for '{title}'", icon="🗑️")
                    st.rerun()

            st.divider()
