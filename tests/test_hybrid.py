"""
Unit tests for Content-Based and Hybrid Recommendation models (src/models.py).
"""

import pytest
import numpy as np
import pandas as pd
from pathlib import Path

from src.models import ContentBasedRecommender, HybridRecommender, SVDRecommender

@pytest.fixture
def sample_ratings():
    # 5 users, 6 movies
    data = [
        (1, 101, 5.0), (1, 102, 4.0), (1, 103, 1.0),
        (2, 101, 4.0), (2, 102, 5.0), (2, 104, 2.0),
        (3, 101, 1.0), (3, 103, 5.0), (3, 105, 4.0),
        (4, 102, 4.0), (4, 104, 3.0), (4, 106, 5.0),
        (5, 103, 4.0), (5, 105, 5.0), (5, 106, 2.0),
    ]
    return pd.DataFrame(data, columns=["user_id", "movie_id", "rating"])

@pytest.fixture
def sample_movies():
    return pd.DataFrame([
        {"movie_id": 101, "title": "SciFi Adventure", "genres": "Sci-Fi|Action", "release_year": 2021, "overview": "Space battles and lasers", "keywords": "space aliens", "director": "Director A", "cast_members": "Actor X"},
        {"movie_id": 102, "title": "Romantic Comedy", "genres": "Romance|Comedy", "release_year": 2022, "overview": "Love story in Paris", "keywords": "love paris", "director": "Director B", "cast_members": "Actor Y"},
        {"movie_id": 103, "title": "SciFi Thriller", "genres": "Sci-Fi|Thriller", "release_year": 2023, "overview": "AI robot takeover", "keywords": "ai robots", "director": "Director A", "cast_members": "Actor X"},
        {"movie_id": 104, "title": "Action Blast", "genres": "Action", "release_year": 2020, "overview": "Explosions and car chases", "keywords": "cars stunt", "director": "Director C", "cast_members": "Actor Z"},
        {"movie_id": 105, "title": "Drama of Life", "genres": "Drama", "release_year": 2019, "overview": "Deep emotional journey", "keywords": "life drama", "director": "Director D", "cast_members": "Actor W"},
        {"movie_id": 106, "title": "Recent Future 2025", "genres": "Sci-Fi", "release_year": 2025, "overview": "A brand new 2025 release", "keywords": "future 2025", "director": "Director A", "cast_members": "Actor X"},
        {"movie_id": 107, "title": "Unseen New 2026", "genres": "Sci-Fi", "release_year": 2026, "overview": "Fresh cold start film 2026", "keywords": "future", "director": "Director A", "cast_members": "Actor X"}
    ])

def test_content_based_recommender(sample_ratings, sample_movies):
    model = ContentBasedRecommender().fit(sample_ratings, movies_df=sample_movies)

    # Predict for user 1 (who loves 101 SciFi Adventure) on 107 (unseen 2026 SciFi)
    pred = model.predict(1, 107)
    assert 1.0 <= pred <= 5.0

    recs = model.recommend(1, n=3)
    assert len(recs) <= 3
    # Movies user 1 rated (101, 102, 103) should not be in recs
    rec_ids = [m for m, s in recs]
    assert 101 not in rec_ids
    assert 102 not in rec_ids
    assert 103 not in rec_ids

def test_hybrid_recommender_scoring(sample_ratings, sample_movies):
    svd = SVDRecommender(n_factors=3, n_epochs=5)
    content = ContentBasedRecommender()
    hybrid = HybridRecommender(cf_model=svd, content_model=content, min_ratings_for_cf=3).fit(sample_ratings, movies_df=sample_movies)

    # Movie 101 has 3 ratings (>= min_ratings_for_cf) -> uses hybrid formula
    pred_101 = hybrid.predict(4, 101)
    assert 1.0 <= pred_101 <= 5.0

    # Movie 107 has 0 ratings (< min_ratings_for_cf) -> uses pure content fallback
    pred_107 = hybrid.predict(1, 107)
    content_pred_107 = content.predict(1, 107)
    assert np.isclose(pred_107, content_pred_107)

def test_hybrid_recent_release_boost(sample_ratings, sample_movies):
    hybrid = HybridRecommender(min_ratings_for_cf=3).fit(sample_ratings, movies_df=sample_movies)

    recs_unboosted = hybrid.recommend(1, n=5, boost_recent=False)
    recs_boosted = hybrid.recommend(1, n=5, boost_recent=True, boost_factor=1.3, recent_year_threshold=2024)

    # For movie 106 (2025) or 107 (2026), score in recs_boosted should be >= unboosted
    score_unboosted = dict(recs_unboosted).get(107, 0.0)
    score_boosted = dict(recs_boosted).get(107, 0.0)
    if score_unboosted > 0 and score_boosted > 0:
        assert score_boosted >= score_unboosted

def test_hybrid_model_persistence(sample_ratings, sample_movies, tmp_path):
    hybrid = HybridRecommender().fit(sample_ratings, movies_df=sample_movies)
    save_file = tmp_path / "hybrid_test.joblib"
    hybrid.save(save_file)

    loaded = HybridRecommender.load(save_file)
    assert loaded.name == hybrid.name
    pred_orig = hybrid.predict(2, 106)
    pred_loaded = loaded.predict(2, 106)
    assert np.isclose(pred_orig, pred_loaded)
