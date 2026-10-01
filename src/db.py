"""
Database management module for SQLite (data/app.db).
Handles schema creation, seeding historical MovieLens data,
and provides parameterized CRUD methods for users, movies, and ratings.
"""

import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any, List
import pandas as pd

from src import config
from src.auth import hash_password

def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    """Returns a SQLite connection with foreign key enforcement and row factory enabled."""
    path = str(db_path or config.DB_PATH)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Optional[Path | str] = None) -> None:
    """Initializes tables and indexes according to the PRD schema."""
    conn = get_connection(db_path)
    with conn:
        # Users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Movies table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                movie_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                genres TEXT,
                release_year INTEGER
            );
        """)
        
        # Ratings table with UNIQUE(user_id, movie_id)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                rating REAL NOT NULL CHECK(rating >= 0.5 AND rating <= 5.0),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, movie_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE
            );
        """)
        
        # Indexes on both foreign keys
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ratings_user ON ratings(user_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ratings_movie ON ratings(movie_id);")
    conn.close()

def add_user(username: str, password_hash: str, db_path: Optional[Path | str] = None) -> int:
    """Creates a new user and returns the new user_id."""
    conn = get_connection(db_path)
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?);",
            (username.strip(), password_hash)
        )
        user_id = cursor.lastrowid
    conn.close()
    return user_id

def get_user(username: str, db_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Fetches user record by username."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_id, username, password_hash, created_at FROM users WHERE username = ?;",
        (username.strip(),)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_user_by_id(user_id: int, db_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Fetches user record by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_id, username, password_hash, created_at FROM users WHERE user_id = ?;",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def upsert_rating(
    user_id: int,
    movie_id: int,
    rating: float,
    timestamp: Optional[str] = None,
    db_path: Optional[Path | str] = None
) -> None:
    """Inserts or updates a user rating for a movie using ON CONFLICT DO UPDATE."""
    conn = get_connection(db_path)
    with conn:
        cursor = conn.cursor()
        if timestamp:
            cursor.execute("""
                INSERT INTO ratings (user_id, movie_id, rating, timestamp)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, movie_id) DO UPDATE SET
                    rating = excluded.rating,
                    timestamp = excluded.timestamp;
            """, (user_id, movie_id, float(rating), timestamp))
        else:
            cursor.execute("""
                INSERT INTO ratings (user_id, movie_id, rating, timestamp)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, movie_id) DO UPDATE SET
                    rating = excluded.rating,
                    timestamp = CURRENT_TIMESTAMP;
            """, (user_id, movie_id, float(rating)))
    conn.close()

def delete_rating(user_id: int, movie_id: int, db_path: Optional[Path | str] = None) -> bool:
    """Deletes a rating record for the specified user and movie."""
    conn = get_connection(db_path)
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM ratings WHERE user_id = ? AND movie_id = ?;", (user_id, movie_id))
        deleted = cursor.rowcount > 0
    conn.close()
    return deleted

def get_user_ratings(user_id: int, db_path: Optional[Path | str] = None) -> pd.DataFrame:
    """Returns a DataFrame of all movies rated by the given user with movie metadata."""
    conn = get_connection(db_path)
    query = """
        SELECT r.rating_id, r.user_id, r.movie_id, r.rating, r.timestamp,
               m.title, m.genres, m.release_year
        FROM ratings r
        JOIN movies m ON r.movie_id = m.movie_id
        WHERE r.user_id = ?
        ORDER BY r.timestamp DESC;
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    conn.close()
    return df

def search_movies(
    title: Optional[str] = None,
    genre: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db_path: Optional[Path | str] = None
) -> pd.DataFrame:
    """
    Searches movies with title search, genre filtering, and release year bounds.
    Uses parameterized SQL to prevent SQL injection.
    """
    conn = get_connection(db_path)
    clauses = ["1=1"]
    params: List[Any] = []
    
    if title and title.strip():
        clauses.append("m.title LIKE ?")
        params.append(f"%{title.strip()}%")
        
    if genre and genre.strip() and genre.strip().lower() != "all":
        clauses.append("m.genres LIKE ?")
        params.append(f"%{genre.strip()}%")
        
    if year_min is not None:
        clauses.append("m.release_year >= ?")
        params.append(int(year_min))
        
    if year_max is not None:
        clauses.append("m.release_year <= ?")
        params.append(int(year_max))
        
    where_clause = " AND ".join(clauses)
    query = f"""
        SELECT m.movie_id, m.title, m.genres, m.release_year,
               COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
               COUNT(r.rating) AS rating_count
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        WHERE {where_clause}
        GROUP BY m.movie_id
        ORDER BY rating_count DESC, m.movie_id ASC
        LIMIT ? OFFSET ?;
    """
    params.extend([limit, offset])
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_movie_stats(
    movie_id: Optional[int] = None,
    db_path: Optional[Path | str] = None
) -> Dict[str, Any] | pd.DataFrame:
    """
    Returns average rating and rating count.
    If movie_id is provided, returns a dict with avg_rating and rating_count.
    If movie_id is None, returns a DataFrame with stats for all movies.
    """
    conn = get_connection(db_path)
    if movie_id is not None:
        query = """
            SELECT COALESCE(ROUND(AVG(rating), 2), 0.0) AS avg_rating,
                   COUNT(rating) AS rating_count
            FROM ratings
            WHERE movie_id = ?;
        """
        cursor = conn.cursor()
        cursor.execute(query, (movie_id,))
        row = cursor.fetchone()
        conn.close()
        return {
            "avg_rating": float(row["avg_rating"]) if row else 0.0,
            "rating_count": int(row["rating_count"]) if row else 0
        }
    else:
        query = """
            SELECT movie_id,
                   COALESCE(ROUND(AVG(rating), 2), 0.0) AS avg_rating,
                   COUNT(rating) AS rating_count
            FROM ratings
            GROUP BY movie_id;
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df

def get_all_ratings(db_path: Optional[Path | str] = None) -> pd.DataFrame:
    """Fetches all ratings from the database."""
    conn = get_connection(db_path)
    df = pd.read_sql_query("SELECT user_id, movie_id, rating, timestamp FROM ratings;", conn)
    conn.close()
    return df

def seed_database(
    movies_df: Optional[pd.DataFrame] = None,
    ratings_df: Optional[pd.DataFrame] = None,
    db_path: Optional[Path | str] = None
) -> None:
    """
    Seeds the SQLite database with cleaned MovieLens movies, users, and ratings.
    Uses parameterized queries and batch inserts for maximum efficiency.
    """
    db_file = Path(db_path or config.DB_PATH)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    init_db(db_file)
    
    conn = get_connection(db_file)
    cursor = conn.cursor()
    
    # 1. Seed Movies
    if movies_df is None:
        movies_path = config.PROCESSED_DATA_DIR / "movies_clean.csv"
        movies_df = pd.read_csv(movies_path)
        
    print(f"[INFO] Seeding {len(movies_df)} movies into SQLite...")
    movie_rows = [
        (int(r["movie_id"]), str(r["title"]), str(r["genres"]), int(r["release_year"]))
        for _, r in movies_df.iterrows()
    ]
    with conn:
        cursor.executemany("""
            INSERT OR REPLACE INTO movies (movie_id, title, genres, release_year)
            VALUES (?, ?, ?, ?);
        """, movie_rows)
        
    # 2. Seed Users & Ratings
    if ratings_df is None:
        ratings_path = config.PROCESSED_DATA_DIR / "ratings_clean.csv"
        ratings_df = pd.read_csv(ratings_path)

    unique_user_ids = sorted(ratings_df["user_id"].unique())
    print(f"[INFO] Seeding {len(unique_user_ids)} historical users into SQLite...")
    
    # Create standard hash for seeded historical users: password is 'movielens'
    default_hash = hash_password("movielens")
    user_rows = [
        (int(uid), f"user_{uid}", default_hash)
        for uid in unique_user_ids
    ]
    with conn:
        cursor.executemany("""
            INSERT OR IGNORE INTO users (user_id, username, password_hash)
            VALUES (?, ?, ?);
        """, user_rows)
        
    print(f"[INFO] Seeding {len(ratings_df)} historical ratings into SQLite...")
    rating_rows = [
        (int(r["user_id"]), int(r["movie_id"]), float(r["rating"]))
        for _, r in ratings_df.iterrows()
    ]
    with conn:
        cursor.executemany("""
            INSERT OR REPLACE INTO ratings (user_id, movie_id, rating)
            VALUES (?, ?, ?);
        """, rating_rows)

    conn.close()
    print("[SUCCESS] Database initialized and seeded successfully.")

if __name__ == "__main__":
    seed_database()
