"""
Unit tests for the reviews and review likes system (src/db.py).
"""

import pytest
from src import db

@pytest.fixture
def temp_db(tmp_path):
    """Fixture providing an isolated temporary database path."""
    db_file = tmp_path / "test_reviews.db"
    db.init_db(db_file)
    return db_file

def test_add_and_get_review(temp_db):
    u1 = db.add_user("alice", "hash1", db_path=temp_db)
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (1, 'Inception', 'Action|Sci-Fi', 2010);")
    conn.close()

    rev_id = db.add_or_update_review(
        user_id=u1,
        movie_id=1,
        rating=4.5,
        body="A mind-bending cinematic masterpiece with great score.",
        title="Mind blown!",
        contains_spoilers=False,
        db_path=temp_db
    )
    assert rev_id > 0

    rev = db.get_review(u1, 1, db_path=temp_db)
    assert rev is not None
    assert rev["rating"] == 4.5
    assert rev["title"] == "Mind blown!"
    assert rev["username"] == "alice"
    assert rev["contains_spoilers"] == 0

    # Auto-upsert into ratings table verified
    ratings_df = db.get_user_ratings(u1, db_path=temp_db)
    assert len(ratings_df) == 1
    assert ratings_df.iloc[0]["rating"] == 4.5

def test_review_validation(temp_db):
    u1 = db.add_user("bob", "hash2", db_path=temp_db)
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (1, 'Movie A', 'Drama', 2020);")
    conn.close()

    # Body too short (<10 chars)
    with pytest.raises(ValueError):
        db.add_or_update_review(u1, 1, 4.0, "Too short", db_path=temp_db)

    # Invalid rating (> 5.0)
    with pytest.raises(ValueError):
        db.add_or_update_review(u1, 1, 6.0, "This rating is way too high for scale.", db_path=temp_db)

    # Invalid rating (< 0.5)
    with pytest.raises(ValueError):
        db.add_or_update_review(u1, 1, 0.0, "This rating is too low for scale.", db_path=temp_db)

def test_review_likes_and_self_like_prevention(temp_db):
    author = db.add_user("author_user", "hash1", db_path=temp_db)
    reader1 = db.add_user("reader_1", "hash2", db_path=temp_db)
    reader2 = db.add_user("reader_2", "hash3", db_path=temp_db)

    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (10, 'Dune', 'Sci-Fi', 2021);")
    conn.close()

    rev_id = db.add_or_update_review(
        user_id=author,
        movie_id=10,
        rating=5.0,
        body="Spectacular visuals and world building, highly recommended.",
        db_path=temp_db
    )

    # Rule: Author cannot like their own review
    with pytest.raises(ValueError, match="Authors cannot like their own reviews"):
        db.toggle_review_like(author, rev_id, db_path=temp_db)

    # Reader 1 likes
    liked, count = db.toggle_review_like(reader1, rev_id, db_path=temp_db)
    assert liked is True
    assert count == 1

    # Reader 2 likes
    liked, count = db.toggle_review_like(reader2, rev_id, db_path=temp_db)
    assert liked is True
    assert count == 2

    # Reader 1 unlikes (toggle)
    liked, count = db.toggle_review_like(reader1, rev_id, db_path=temp_db)
    assert liked is False
    assert count == 1

def test_delete_review(temp_db):
    u = db.add_user("charlie", "hash1", db_path=temp_db)
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year) VALUES (5, 'Heat', 'Action|Crime', 1995);")
    conn.close()

    db.add_or_update_review(u, 5, 4.0, "Great crime thriller with legendary acting.", db_path=temp_db)
    assert db.get_review(u, 5, db_path=temp_db) is not None

    deleted = db.delete_review(u, 5, db_path=temp_db)
    assert deleted is True
    assert db.get_review(u, 5, db_path=temp_db) is None

def test_user_journal_and_stats(temp_db):
    u = db.add_user("dana", "hash1", db_path=temp_db)
    conn = db.get_connection(temp_db)
    with conn:
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year, runtime) VALUES (1, 'Film 1', 'Sci-Fi', 2024, 120);")
        conn.execute("INSERT INTO movies (movie_id, title, genres, release_year, runtime) VALUES (2, 'Film 2', 'Sci-Fi|Action', 2025, 90);")
    conn.close()

    db.upsert_rating(u, 1, 4.0, db_path=temp_db)
    db.add_or_update_review(u, 2, 5.0, "Incredible experience in IMAX 70mm.", db_path=temp_db)

    stats = db.get_user_journal_stats(u, db_path=temp_db)
    assert stats["total_logged"] == 2
    assert stats["total_reviews"] == 1
    assert stats["avg_rating"] == 4.5
    assert stats["hours_watched"] == 3.5  # (120 + 90) / 60
    assert stats["top_genre"] == "Sci-Fi"

    journal = db.get_user_journal(u, db_path=temp_db)
    assert len(journal) == 2
