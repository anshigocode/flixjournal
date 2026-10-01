"""
Unit tests for data_prep module.
"""

import pytest
import pandas as pd
import numpy as np

from src.data_prep import (
    extract_release_year,
    clean_movie_title,
    extract_genres_list,
    clean_movies,
    clean_ratings,
    filter_sparse_data,
    build_user_movie_matrix,
    split_train_test
)

def test_extract_release_year():
    assert extract_release_year("Toy Story (1995)") == 1995
    assert extract_release_year("Batman (1989)") == 1989
    assert extract_release_year("Unknown Movie", "01-Jan-1994") == 1994
    assert extract_release_year("Movie Without Year") is None

def test_clean_movie_title():
    assert clean_movie_title("  Toy Story (1995)  ") == "Toy Story (1995)"
    assert clean_movie_title(None) == ""

def test_extract_genres_list():
    row = pd.Series({"Action": 1, "Comedy": 1, "Drama": 0, "unknown": 0})
    genre_str = extract_genres_list(row)
    assert "Action" in genre_str
    assert "Comedy" in genre_str
    assert "Drama" not in genre_str

    empty_row = pd.Series({"Action": 0, "Comedy": 0, "unknown": 1})
    assert extract_genres_list(empty_row) == "Unknown"

def test_clean_movies():
    raw_movies = pd.DataFrame({
        "movie_id": [1, 2, 2],
        "title": ["Toy Story (1995)", "GoldenEye (1995)", "GoldenEye (1995)"],
        "release_date": ["01-Jan-1995", "01-Jan-1995", "01-Jan-1995"],
        "video_release_date": [None, None, None],
        "imdb_url": ["http://...", "http://...", "http://..."],
        "unknown": [0, 0, 0],
        "Action": [0, 1, 1],
        "Animation": [1, 0, 0],
        "Comedy": [1, 0, 0],
    })
    # Fill any missing genre columns with 0
    cleaned = clean_movies(raw_movies)
    assert len(cleaned) == 2
    assert "release_year" in cleaned.columns
    assert cleaned.loc[cleaned["movie_id"] == 1, "release_year"].values[0] == 1995
    assert "Animation|Comedy" in cleaned.loc[cleaned["movie_id"] == 1, "genres"].values[0]

def test_clean_ratings():
    raw_ratings = pd.DataFrame({
        "user_id": [1, 1, 2, 3, 4],
        "movie_id": [10, 10, 20, 30, 40],
        "rating": [4.0, 5.0, 3.0, 6.0, np.nan],  # duplicate for user 1, out-of-bound 6.0, nan
        "timestamp": [100, 200, 150, 160, 170]
    })
    cleaned = clean_ratings(raw_ratings)
    # user 1 movie 10 duplicate should keep the last (rating 5.0)
    # out-of-bound 6.0 and nan should be dropped
    assert len(cleaned) == 2
    u1_rating = cleaned[(cleaned["user_id"] == 1) & (cleaned["movie_id"] == 10)]["rating"].values[0]
    assert u1_rating == 5.0

def test_filter_sparse_data():
    ratings = pd.DataFrame({
        "user_id": [1, 1, 1, 2, 2, 3],
        "movie_id": [10, 20, 30, 10, 20, 10],
        "rating": [4, 5, 3, 2, 4, 5],
        "timestamp": [1, 2, 3, 4, 5, 6]
    })
    # Min user count = 2 -> user 3 dropped
    # Min movie count = 2 -> movie 30 dropped
    # After movie 30 dropped, user 1 has 2 ratings remaining
    filtered = filter_sparse_data(ratings, min_user_ratings=2, min_movie_ratings=2)
    assert 3 not in filtered["user_id"].values
    assert 30 not in filtered["movie_id"].values
    assert len(filtered) == 4

def test_build_user_movie_matrix():
    ratings = pd.DataFrame({
        "user_id": [1, 1, 2],
        "movie_id": [10, 20, 10],
        "rating": [4.0, 5.0, 3.0]
    })
    matrix = build_user_movie_matrix(ratings, fill_value=0.0)
    assert matrix.shape == (2, 2)
    assert matrix.loc[1, 10] == 4.0
    assert matrix.loc[1, 20] == 5.0
    assert matrix.loc[2, 20] == 0.0

def test_split_train_test():
    ratings = pd.DataFrame({
        "user_id": list(range(100)),
        "movie_id": list(range(100)),
        "rating": [4.0] * 100,
        "timestamp": list(range(100))
    })
    train, test = split_train_test(ratings, test_size=0.2, random_state=42)
    assert len(train) == 80
    assert len(test) == 20
