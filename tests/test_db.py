"""
Unit tests for the SQLite database layer (src/db.py) and auth (src/auth.py).
"""

import pytest
import sqlite3
import pandas as pd
from pathlib import Path

from src import db, auth

@pytest.fixture
def temp_db(tmp_path):
    """Fixture providing an isolated temporary database path."""
    db_file = tmp_path / "test_app.db"
    db.init_db(db_file)
    return db_file

def test_auth_hashing():
    pw = "secret_password123"
    hashed = auth.hash_password(pw)
    assert hashed != pw
    assert auth.verify_password(pw, hashed) is True
    assert auth.verify_password("wrong_password", hashed) is False

def test_user_creation_and_retrieval(temp_db):
    hashed_pw = auth.hash_password("password123")
    user_id = db.add_user("testuser", hashed_pw, db_path=temp_db)
    assert user_id > 0

    user = db.get_user("testuser", db_path=temp_db)
    assert user is not None
    assert user["user_id"] == user_id
    assert user["username"] == "testuser"
    assert user["password_hash"] == hashed_pw

    # Test get_user_by_id
    user_by_id = db.get_user_by_id(user_id, db_path=temp_db)
    assert user_by_id["username"] == "testuser"

    # Test non-existent user
    assert db.get_user("nonexistent", db_path=temp_db) is None

    # Test duplicate username raises IntegrityError
    with pytest.raises(sqlite3.IntegrityError):
        db.add_user("testuser", hashed_pw, db_path=temp_db)

def test_ratings_upsert_and_history(temp_db):
    hashed_pw = auth.hash_password("pw")
    user_id = db.add_user("rater", hashed_pw, db_path=temp_db)

    # Insert test movie directly
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (1, 'Toy Story (1995)', 'Animation|Comedy', 1995);")
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (2, 'GoldenEye (1995)', 'Action|Adventure', 1995);")
    conn.close()

    # Insert rating
    db.upsert_rating(user_id, 1, 4.0, db_path=temp_db)
    user_ratings = db.get_user_ratings(user_id, db_path=temp_db)
    assert len(user_ratings) == 1
    assert user_ratings.iloc[0]["rating"] == 4.0
    assert user_ratings.iloc[0]["title"] == "Toy Story (1995)"

    # Upsert (update existing rating)
    db.upsert_rating(user_id, 1, 5.0, db_path=temp_db)
    user_ratings_updated = db.get_user_ratings(user_id, db_path=temp_db)
    assert len(user_ratings_updated) == 1
    assert user_ratings_updated.iloc[0]["rating"] == 5.0

    # Add second rating
    db.upsert_rating(user_id, 2, 3.5, db_path=temp_db)
    assert len(db.get_user_ratings(user_id, db_path=temp_db)) == 2

    # Delete rating
    deleted = db.delete_rating(user_id, 1, db_path=temp_db)
    assert deleted is True
    remaining = db.get_user_ratings(user_id, db_path=temp_db)
    assert len(remaining) == 1
    assert remaining.iloc[0]["movie_id"] == 2

def test_search_movies_and_stats(temp_db):
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (10, 'The Matrix (1999)', 'Action|Sci-Fi', 1999);")
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (20, 'Star Wars (1977)', 'Action|Adventure|Sci-Fi', 1977);")
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (30, 'Casablanca (1942)', 'Drama|Romance', 1942);")
    conn.close()

    u1 = db.add_user("u1", "hash1", db_path=temp_db)
    u2 = db.add_user("u2", "hash2", db_path=temp_db)

    db.upsert_rating(u1, 10, 5.0, db_path=temp_db)
    db.upsert_rating(u2, 10, 4.0, db_path=temp_db)
    db.upsert_rating(u1, 20, 4.0, db_path=temp_db)

    # Search by title
    matrix_res = db.search_movies(title="Matrix", db_path=temp_db)
    assert len(matrix_res) == 1
    assert matrix_res.iloc[0]["movie_id"] == 10
    assert matrix_res.iloc[0]["rating_count"] == 2
    assert matrix_res.iloc[0]["avg_rating"] == 4.5

    # Filter by genre
    scifi_res = db.search_movies(genre="Sci-Fi", db_path=temp_db)
    assert len(scifi_res) == 2

    # Filter by year
    classic_res = db.search_movies(year_max=1950, db_path=temp_db)
    assert len(classic_res) == 1
    assert classic_res.iloc[0]["title"] == "Casablanca (1942)"

    # Get stats
    stats_10 = db.get_movie_stats(10, db_path=temp_db)
    assert stats_10["rating_count"] == 2
    assert stats_10["avg_rating"] == 4.5
