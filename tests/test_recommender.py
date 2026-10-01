"""
Unit tests for RecommenderService (src/recommender.py).
"""

import pytest
import sqlite3
import pandas as pd
from pathlib import Path

from src import config, db
from src.models import UserBasedCF, ItemBasedCF, SVDRecommender
from src.recommender import RecommenderService

@pytest.fixture
def rec_test_env(tmp_path):
    """Sets up an isolated database and trained models in tmp_path."""
    db_file = tmp_path / "test_app.db"
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    
    db.init_db(db_file)
    conn = db.get_connection(db_file)
    with conn:
        # Insert 10 movies
        for mid in range(1, 11):
            genre = "Action" if mid <= 5 else "Comedy"
            conn.execute(
                "INSERT INTO movies (movie_id, title, genres, release_year) VALUES (?, ?, ?, 1995);",
                (mid, f"Movie {mid}", genre)
            )
        # Create user 1..5 with varying ratings
        for uid in range(1, 6):
            conn.execute("INSERT INTO users (user_id, username, password_hash) VALUES (?, ?, 'hash');", (uid, f"user_{uid}"))
            # Each user rates movies 1..6
            for mid in range(1, 7):
                r = 3.0 + (uid + mid) % 3
                conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, ?, ?);", (uid, mid, float(r)))
    conn.close()

    # Create and save a mock SVD model
    ratings_df = db.get_all_ratings(db_file)
    svd = SVDRecommender(n_factors=3, n_epochs=3).fit(ratings_df)
    svd.save(models_dir / "svd.joblib")
    
    ibcf = ItemBasedCF().fit(ratings_df)
    ibcf.save(models_dir / "item_cf.joblib")

    service = RecommenderService(models_dir=models_dir, db_path=db_file, min_ratings=5)
    return service, db_file

def test_cold_start_fallback_for_new_user(rec_test_env):
    service, db_file = rec_test_env
    # User 99 has 0 ratings (< 5)
    recs, is_fallback, msg = service.get_recommendations(user_id=99, model_name="svd", n=4)
    
    assert is_fallback is True
    assert "fewer than minimum 5" in msg
    assert len(recs) == 4
    assert "predicted_rating" in recs.columns
    # Check that predicted_rating is sorted descending
    ratings = recs["predicted_rating"].tolist()
    assert ratings == sorted(ratings, reverse=True)

def test_cold_start_never_recommends_already_rated(rec_test_env):
    service, db_file = rec_test_env
    # Create user with 2 ratings (< 5)
    uid = db.add_user("cold_user", "hash", db_path=db_file)
    db.upsert_rating(uid, 1, 5.0, db_path=db_file)
    db.upsert_rating(uid, 2, 4.0, db_path=db_file)

    recs, is_fallback, _ = service.get_recommendations(user_id=uid, model_name="svd", n=10)
    assert is_fallback is True
    rec_ids = recs["movie_id"].tolist()
    assert 1 not in rec_ids
    assert 2 not in rec_ids

def test_personalized_recommendation(rec_test_env):
    service, db_file = rec_test_env
    # User 1 has 6 ratings (>= 5)
    recs, is_fallback, msg = service.get_recommendations(user_id=1, model_name="svd", n=3)
    assert is_fallback is False
    assert len(recs) <= 3
    # User 1 rated 1..6, so candidates are 7..10
    rec_ids = recs["movie_id"].tolist()
    for mid in [1, 2, 3, 4, 5, 6]:
        assert mid not in rec_ids
    for mid in rec_ids:
        assert mid in [7, 8, 9, 10]

def test_genre_filter(rec_test_env):
    service, db_file = rec_test_env
    # Recommend only Action movies (movies 1..5)
    # User 1 rated 1..6, so unseen Action movies are none (all are Comedy: 7..10)
    recs, is_fallback, msg = service.get_recommendations(user_id=1, model_name="svd", n=5, genre="Action")
    # All Action movies already rated by user 1, so should return empty dataframe
    assert recs.empty

    # Try genre="Comedy"
    recs_comedy, _, _ = service.get_recommendations(user_id=1, model_name="svd", n=5, genre="Comedy")
    assert not recs_comedy.empty
    for g in recs_comedy["genres"]:
        assert "Comedy" in g

def test_user_rated_all_movies(rec_test_env):
    service, db_file = rec_test_env
    # User 2 rates all remaining movies 7..10
    for mid in range(7, 11):
        db.upsert_rating(2, mid, 4.0, db_path=db_file)

    recs, is_fallback, msg = service.get_recommendations(user_id=2, model_name="svd", n=5)
    assert recs.empty
    assert "No unseen movies match" in msg
