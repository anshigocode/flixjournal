"""
Unit tests for collaborative filtering models (src/models.py).
"""

import pytest
import numpy as np
import pandas as pd
from pathlib import Path

from src.models import UserBasedCF, ItemBasedCF, SVDRecommender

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

def test_user_based_cf(sample_ratings):
    model = UserBasedCF(k=2).fit(sample_ratings)
    
    # Predict rating for user 1 and unseen movie 104
    pred = model.predict(1, 104)
    assert 1.0 <= pred <= 5.0

    # Recommend top 2 for user 1
    recs = model.recommend(1, n=2)
    assert len(recs) <= 2
    
    # User 1 rated 101, 102, 103 -> recs must NOT include them
    rec_movie_ids = [m for m, s in recs]
    assert 101 not in rec_movie_ids
    assert 102 not in rec_movie_ids
    assert 103 not in rec_movie_ids

    # Recs must be sorted descending
    if len(recs) == 2:
        assert recs[0][1] >= recs[1][1]

def test_item_based_cf(sample_ratings):
    model = ItemBasedCF(k=2).fit(sample_ratings)
    
    # Predict rating for user 2 and unseen movie 103
    pred = model.predict(2, 103)
    assert 1.0 <= pred <= 5.0

    # Recommend top 3 for user 2
    recs = model.recommend(2, n=3)
    rec_movie_ids = [m for m, s in recs]
    # User 2 rated 101, 102, 104
    assert 101 not in rec_movie_ids
    assert 102 not in rec_movie_ids
    assert 104 not in rec_movie_ids

def test_svd_recommender(sample_ratings):
    model = SVDRecommender(n_factors=5, n_epochs=5).fit(sample_ratings)
    
    # Predict rating
    pred = model.predict(3, 102)
    assert 1.0 <= pred <= 5.0

    # Recommend top 2 for user 3
    recs = model.recommend(3, n=2)
    rec_movie_ids = [m for m, s in recs]
    # User 3 rated 101, 103, 105
    assert 101 not in rec_movie_ids
    assert 103 not in rec_movie_ids
    assert 105 not in rec_movie_ids

def test_model_persistence(sample_ratings, tmp_path):
    model = UserBasedCF(k=2).fit(sample_ratings)
    save_file = tmp_path / "ubcf_test.joblib"
    model.save(save_file)

    loaded = UserBasedCF.load(save_file)
    assert loaded.name == model.name
    pred_orig = model.predict(1, 104)
    pred_loaded = loaded.predict(1, 104)
    assert np.isclose(pred_orig, pred_loaded)

def test_unknown_movie_and_user_handling(sample_ratings):
    ubcf = UserBasedCF().fit(sample_ratings)
    ibcf = ItemBasedCF().fit(sample_ratings)
    svd = SVDRecommender(n_factors=3, n_epochs=3).fit(sample_ratings)

    # Unknown movie id 99999
    for m in [ubcf, ibcf, svd]:
        pred_unknown_movie = m.predict(user_id=1, movie_id=99999)
        assert 1.0 <= pred_unknown_movie <= 5.0

        pred_unknown_user = m.predict(user_id=99999, movie_id=101)
        assert 1.0 <= pred_unknown_user <= 5.0

