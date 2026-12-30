"""
Database management module for SQLite (data/app.db).
Handles schema creation, seeding historical MovieLens and TMDB data,
and provides parameterized CRUD methods for users, movies, ratings, reviews, and journal entries.
"""

import sqlite3
import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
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
    """Initializes tables, columns, indexes, and FTS5 search according to schema."""
    conn = get_connection(db_path)
    with conn:
        # 1. Users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # 2. Movies table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                movie_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                genres TEXT,
                release_year INTEGER,
                poster_url TEXT,
                tmdb_id INTEGER UNIQUE,
                imdb_id TEXT,
                original_title TEXT,
                overview TEXT,
                tagline TEXT,
                release_date TEXT,
                runtime INTEGER,
                original_language TEXT,
                poster_path TEXT,
                backdrop_path TEXT,
                tmdb_vote_average REAL DEFAULT 0.0,
                tmdb_vote_count INTEGER DEFAULT 0,
                popularity REAL DEFAULT 0.0,
                director TEXT,
                cast_members TEXT,
                keywords TEXT
            );
        """)

        # Ensure any missing columns exist if table was created in older schema
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(movies);")
        existing_cols = {row["name"] for row in cur.fetchall()}
        cols_to_check = [
            ("tmdb_id", "INTEGER"),
            ("imdb_id", "TEXT"),
            ("original_title", "TEXT"),
            ("overview", "TEXT"),
            ("tagline", "TEXT"),
            ("release_date", "TEXT"),
            ("runtime", "INTEGER"),
            ("original_language", "TEXT"),
            ("poster_path", "TEXT"),
            ("backdrop_path", "TEXT"),
            ("tmdb_vote_average", "REAL DEFAULT 0.0"),
            ("tmdb_vote_count", "INTEGER DEFAULT 0"),
            ("popularity", "REAL DEFAULT 0.0"),
            ("director", "TEXT"),
            ("cast_members", "TEXT"),
            ("keywords", "TEXT"),
        ]
        for col_name, col_def in cols_to_check:
            if col_name not in existing_cols:
                try:
                    conn.execute(f"ALTER TABLE movies ADD COLUMN {col_name} {col_def};")
                except Exception:
                    pass
        
        # 3. Ratings table with UNIQUE(user_id, movie_id)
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
        
        # Indexes on ratings
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ratings_user ON ratings(user_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ratings_movie ON ratings(movie_id);")

        # Indexes on movies
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies(tmdb_id) WHERE tmdb_id IS NOT NULL;")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(release_year);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movies_popularity ON movies(popularity DESC);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movies_genres ON movies(genres);")

        # 4. Reviews table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                rating REAL NOT NULL CHECK(rating >= 0.5 AND rating <= 5.0),
                title TEXT NULL,
                body TEXT NOT NULL,
                contains_spoilers INTEGER NOT NULL DEFAULT 0,
                watched_on DATE NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, movie_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(movie_id, created_at DESC);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id, created_at DESC);")

        # 5. Review Likes table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_likes (
                user_id INTEGER NOT NULL,
                review_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, review_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY(review_id) REFERENCES reviews(review_id) ON DELETE CASCADE
            );
        """)

        # 6. FTS5 Virtual Table & triggers
        try:
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS movies_fts USING fts5(
                    title,
                    original_title,
                    director,
                    keywords,
                    content='movies',
                    content_rowid='movie_id'
                );
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS movies_ai AFTER INSERT ON movies BEGIN
                    INSERT INTO movies_fts(rowid, title, original_title, director, keywords)
                    VALUES (new.movie_id, COALESCE(new.title, ''), COALESCE(new.original_title, ''), COALESCE(new.director, ''), COALESCE(new.keywords, ''));
                END;
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS movies_ad AFTER DELETE ON movies BEGIN
                    INSERT INTO movies_fts(movies_fts, rowid, title, original_title, director, keywords)
                    VALUES ('delete', old.movie_id, old.title, old.original_title, old.director, old.keywords);
                END;
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS movies_au AFTER UPDATE ON movies BEGIN
                    INSERT INTO movies_fts(movies_fts, rowid, title, original_title, director, keywords)
                    VALUES ('delete', old.movie_id, old.title, old.original_title, old.director, old.keywords);
                    INSERT INTO movies_fts(rowid, title, original_title, director, keywords)
                    VALUES (new.movie_id, COALESCE(new.title, ''), COALESCE(new.original_title, ''), COALESCE(new.director, ''), COALESCE(new.keywords, ''));
                END;
            """)
        except Exception:
            pass
            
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
               m.title, m.genres, m.release_year, m.poster_url, m.poster_path, m.backdrop_path, m.runtime
        FROM ratings r
        JOIN movies m ON r.movie_id = m.movie_id
        WHERE r.user_id = ?
        ORDER BY r.timestamp DESC;
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    conn.close()
    return df

def get_movie_by_id(movie_id: int, db_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Fetches complete movie details by movie_id including community stats."""
    conn = get_connection(db_path)
    query = """
        SELECT m.*,
               COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
               COUNT(r.rating) AS rating_count
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        WHERE m.movie_id = ?
        GROUP BY m.movie_id;
    """
    cursor = conn.cursor()
    cursor.execute(query, (movie_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def search_movies(
    title: Optional[str] = None,
    genre: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    language: Optional[str] = None,
    sort_by: str = "popularity",
    limit: int = 24,
    offset: int = 0,
    db_path: Optional[Path | str] = None
) -> pd.DataFrame:
    """
    Searches movies with title search, genre filtering, language, and release year bounds.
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

    if language and language.strip() and language.strip().lower() != "all":
        clauses.append("m.original_language = ?")
        params.append(language.strip().lower())
        
    where_clause = " AND ".join(clauses)

    order_clause = "m.popularity DESC, rating_count DESC, m.movie_id ASC"
    if sort_by == "rating":
        order_clause = "avg_rating DESC, rating_count DESC, m.popularity DESC"
    elif sort_by == "release_date" or sort_by == "year":
        order_clause = "m.release_year DESC, m.popularity DESC"
    elif sort_by == "title":
        order_clause = "m.title ASC"
    elif sort_by == "ratings_count":
        order_clause = "rating_count DESC, m.popularity DESC"

    query = f"""
        SELECT m.movie_id, m.title, m.original_title, m.genres, m.release_year,
               m.poster_url, m.poster_path, m.backdrop_path, m.popularity, m.runtime,
               m.overview, m.director, m.original_language,
               COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
               COUNT(r.rating) AS rating_count
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        WHERE {where_clause}
        GROUP BY m.movie_id
        ORDER BY {order_clause}
        LIMIT ? OFFSET ?;
    """
    params.extend([limit, offset])
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def count_search_movies(
    title: Optional[str] = None,
    genre: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    language: Optional[str] = None,
    db_path: Optional[Path | str] = None
) -> int:
    """Returns the total count of movies matching search filters for pagination."""
    conn = get_connection(db_path)
    clauses = ["1=1"]
    params: List[Any] = []
    
    if title and title.strip():
        clauses.append("title LIKE ?")
        params.append(f"%{title.strip()}%")
        
    if genre and genre.strip() and genre.strip().lower() != "all":
        clauses.append("genres LIKE ?")
        params.append(f"%{genre.strip()}%")
        
    if year_min is not None:
        clauses.append("release_year >= ?")
        params.append(int(year_min))
        
    if year_max is not None:
        clauses.append("release_year <= ?")
        params.append(int(year_max))

    if language and language.strip() and language.strip().lower() != "all":
        clauses.append("original_language = ?")
        params.append(language.strip().lower())
        
    where_clause = " AND ".join(clauses)
    query = f"SELECT COUNT(*) AS total FROM movies WHERE {where_clause};"
    cursor = conn.cursor()
    cursor.execute(query, params)
    row = cursor.fetchone()
    conn.close()
    return int(row["total"]) if row else 0

def search_movies_fts(
    query_str: str,
    limit: int = 24,
    offset: int = 0,
    db_path: Optional[Path | str] = None
) -> pd.DataFrame:
    """
    Searches movies using FTS5 full-text search across title, original_title, director, keywords.
    Falls back to LIKE search if FTS syntax errors occur or if FTS is unavailable.
    """
    if not query_str or not query_str.strip():
        return search_movies(limit=limit, offset=offset, db_path=db_path)

    clean_str = query_str.strip()
    # Format FTS5 query with prefix matching on each term
    tokens = [t for t in clean_str.replace('"', '').replace("'", '').split() if t]
    fts_match_query = " ".join(f'"{t}"*' for t in tokens)

    conn = get_connection(db_path)
    try:
        query = """
            SELECT m.movie_id, m.title, m.original_title, m.genres, m.release_year,
                   m.poster_url, m.poster_path, m.backdrop_path, m.popularity, m.runtime,
                   m.overview, m.director, m.original_language,
                   COALESCE(ROUND(AVG(r.rating), 2), 0.0) AS avg_rating,
                   COUNT(r.rating) AS rating_count
            FROM movies_fts fts
            JOIN movies m ON fts.rowid = m.movie_id
            LEFT JOIN ratings r ON m.movie_id = r.movie_id
            WHERE movies_fts MATCH ?
            GROUP BY m.movie_id
            ORDER BY rank, m.popularity DESC
            LIMIT ? OFFSET ?;
        """
        df = pd.read_sql_query(query, conn, params=(fts_match_query, limit, offset))
        conn.close()
        if not df.empty:
            return df
    except Exception:
        pass
    
    # Fallback to standard LIKE search
    return search_movies(title=clean_str, limit=limit, offset=offset, db_path=db_path)

# ==============================================================================
# REVIEWS & SOCIAL CRUD
# ==============================================================================

def add_or_update_review(
    user_id: int,
    movie_id: int,
    rating: float,
    body: str,
    title: Optional[str] = None,
    contains_spoilers: bool = False,
    watched_on: Optional[str] = None,
    db_path: Optional[Path | str] = None
) -> int:
    """
    Inserts or updates a movie review. Also automatically upserts the rating into `ratings`
    so recommendation engines immediately register the user's score.
    
    Validations:
    - rating: 0.5 to 5.0
    - body: 10 to 2000 chars
    - title: max 80 chars
    """
    rating = float(rating)
    if rating < 0.5 or rating > 5.0:
        raise ValueError("Rating must be between 0.5 and 5.0")
        
    body_clean = body.strip()
    if len(body_clean) < 10 or len(body_clean) > 2000:
        raise ValueError(f"Review body must be between 10 and 2000 characters (got {len(body_clean)})")

    title_clean = title.strip()[:80] if title and title.strip() else None
    spoilers_int = 1 if contains_spoilers else 0
    watched_val = watched_on.strip() if watched_on and watched_on.strip() else datetime.date.today().isoformat()

    conn = get_connection(db_path)
    with conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reviews (user_id, movie_id, rating, title, body, contains_spoilers, watched_on, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, movie_id) DO UPDATE SET
                rating = excluded.rating,
                title = excluded.title,
                body = excluded.body,
                contains_spoilers = excluded.contains_spoilers,
                watched_on = excluded.watched_on,
                updated_at = CURRENT_TIMESTAMP;
        """, (user_id, movie_id, rating, title_clean, body_clean, spoilers_int, watched_val))
        
        # Auto-upsert into ratings table
        cursor.execute("""
            INSERT INTO ratings (user_id, movie_id, rating, timestamp)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, movie_id) DO UPDATE SET
                rating = excluded.rating,
                timestamp = CURRENT_TIMESTAMP;
        """, (user_id, movie_id, rating))
        
        # Retrieve review_id
        cursor.execute("SELECT review_id FROM reviews WHERE user_id = ? AND movie_id = ?;", (user_id, movie_id))
        row = cursor.fetchone()
        review_id = int(row["review_id"]) if row else 0

    conn.close()
    return review_id

def delete_review(user_id: int, movie_id: int, db_path: Optional[Path | str] = None) -> bool:
    """Deletes a review for a movie by user_id."""
    conn = get_connection(db_path)
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reviews WHERE user_id = ? AND movie_id = ?;", (user_id, movie_id))
        deleted = cursor.rowcount > 0
    conn.close()
    return deleted

def get_review(user_id: int, movie_id: int, db_path: Optional[Path | str] = None) -> Optional[Dict[str, Any]]:
    """Gets a specific user's review for a movie."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.*, u.username
        FROM reviews r
        JOIN users u ON r.user_id = u.user_id
        WHERE r.user_id = ? AND r.movie_id = ?;
    """, (user_id, movie_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_movie_reviews(
    movie_id: int,
    sort_by: str = "helpful",
    current_user_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db_path: Optional[Path | str] = None
) -> List[Dict[str, Any]]:
    """
    Fetches all reviews for a movie with author username, like counts, and whether current_user_id liked each review.
    Sort options: "helpful", "newest", "highest", "lowest".
    """
    conn = get_connection(db_path)
    order_clause = "like_count DESC, r.created_at DESC"
    if sort_by == "newest":
        order_clause = "r.created_at DESC"
    elif sort_by == "highest":
        order_clause = "r.rating DESC, r.created_at DESC"
    elif sort_by == "lowest":
        order_clause = "r.rating ASC, r.created_at DESC"

    user_liked_select = "0 AS user_has_liked"
    if current_user_id:
        user_liked_select = f"EXISTS(SELECT 1 FROM review_likes rl2 WHERE rl2.review_id = r.review_id AND rl2.user_id = {int(current_user_id)}) AS user_has_liked"

    query = f"""
        SELECT r.review_id, r.user_id, r.movie_id, r.rating, r.title, r.body,
               r.contains_spoilers, r.watched_on, r.created_at, r.updated_at,
               u.username,
               COUNT(rl.user_id) AS like_count,
               {user_liked_select}
        FROM reviews r
        JOIN users u ON r.user_id = u.user_id
        LEFT JOIN review_likes rl ON r.review_id = rl.review_id
        WHERE r.movie_id = ?
        GROUP BY r.review_id
        ORDER BY {order_clause}
        LIMIT ? OFFSET ?;
    """
    cursor = conn.cursor()
    cursor.execute(query, (movie_id, limit, offset))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def toggle_review_like(
    user_id: int,
    review_id: int,
    db_path: Optional[Path | str] = None
) -> Tuple[bool, int]:
    """
    Toggles a like for a review.
    Enforces rule: User CANNOT like their own review.
    Returns: (is_liked: bool, new_like_count: int)
    """
    conn = get_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            # Verify review exists and user is not the author
            cursor.execute("SELECT user_id FROM reviews WHERE review_id = ?;", (review_id,))
            review = cursor.fetchone()
            if not review:
                raise ValueError("Review not found.")
            if review["user_id"] == user_id:
                raise ValueError("Authors cannot like their own reviews.")

            # Check if already liked
            cursor.execute("SELECT 1 FROM review_likes WHERE user_id = ? AND review_id = ?;", (user_id, review_id))
            liked = cursor.fetchone() is not None

            if liked:
                cursor.execute("DELETE FROM review_likes WHERE user_id = ? AND review_id = ?;", (user_id, review_id))
                is_liked = False
            else:
                cursor.execute("INSERT INTO review_likes (user_id, review_id) VALUES (?, ?);", (user_id, review_id))
                is_liked = True

            cursor.execute("SELECT COUNT(*) AS c FROM review_likes WHERE review_id = ?;", (review_id,))
            new_count = cursor.fetchone()["c"]
        return is_liked, int(new_count)
    finally:
        conn.close()

# ==============================================================================
# JOURNAL & COMMUNITY STATS
# ==============================================================================

def get_user_journal(
    user_id: int,
    year: Optional[int] = None,
    min_rating: Optional[float] = None,
    has_review_only: bool = False,
    limit: int = 100,
    offset: int = 0,
    db_path: Optional[Path | str] = None
) -> pd.DataFrame:
    """
    Retrieves user's movie logging history (ratings + reviews) for the My Journal diary timeline.
    Ordered by watched_on / timestamp descending.
    """
    conn = get_connection(db_path)
    clauses = ["r.user_id = ?"]
    params: List[Any] = [user_id]

    if year is not None:
        clauses.append("(strftime('%Y', COALESCE(rev.watched_on, r.timestamp)) = ?)")
        params.append(str(year))

    if min_rating is not None:
        clauses.append("r.rating >= ?")
        params.append(float(min_rating))

    if has_review_only:
        clauses.append("rev.review_id IS NOT NULL")

    where_clause = " AND ".join(clauses)
    query = f"""
        SELECT r.rating_id, r.user_id, r.movie_id, r.rating, r.timestamp,
               COALESCE(rev.watched_on, DATE(r.timestamp)) AS watched_date,
               m.title, m.release_year, m.poster_url, m.poster_path, m.backdrop_path,
               m.runtime, m.genres, m.overview,
               rev.review_id, rev.title AS review_title, rev.body AS review_body,
               rev.contains_spoilers, rev.created_at AS review_created_at
        FROM ratings r
        JOIN movies m ON r.movie_id = m.movie_id
        LEFT JOIN reviews rev ON r.user_id = rev.user_id AND r.movie_id = rev.movie_id
        WHERE {where_clause}
        ORDER BY watched_date DESC, r.timestamp DESC
        LIMIT ? OFFSET ?;
    """
    params.extend([limit, offset])
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_user_journal_stats(user_id: int, db_path: Optional[Path | str] = None) -> Dict[str, Any]:
    """
    Calculates summary metrics for the My Journal stats strip:
    - total_logged (ratings count)
    - total_reviews (reviews count)
    - avg_rating
    - hours_watched (sum of runtimes / 60)
    - top_genre (most frequent genre)
    """
    conn = get_connection(db_path)
    query = """
        SELECT r.rating, m.runtime, m.genres
        FROM ratings r
        JOIN movies m ON r.movie_id = m.movie_id
        WHERE r.user_id = ?;
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    
    # Review count
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS total_revs FROM reviews WHERE user_id = ?;", (user_id,))
    rev_row = cur.fetchone()
    total_reviews = int(rev_row["total_revs"]) if rev_row else 0
    conn.close()

    if df.empty:
        return {
            "total_logged": 0,
            "total_reviews": 0,
            "avg_rating": 0.0,
            "hours_watched": 0.0,
            "top_genre": "None"
        }

    total_logged = len(df)
    avg_rating = round(float(df["rating"].mean()), 2)
    valid_runtimes = df["runtime"].dropna()
    hours_watched = round(float(valid_runtimes.sum()) / 60.0, 1)

    # Calculate top genre
    all_genres = []
    for g_str in df["genres"].dropna():
        for g in str(g_str).split("|"):
            g = g.strip()
            if g and g.lower() != "(no genres listed)":
                all_genres.append(g)

    top_genre = pd.Series(all_genres).value_counts().index[0] if all_genres else "None"

    return {
        "total_logged": total_logged,
        "total_reviews": total_reviews,
        "avg_rating": avg_rating,
        "hours_watched": hours_watched,
        "top_genre": top_genre
    }

def get_movie_community_stats(movie_id: int, db_path: Optional[Path | str] = None) -> Dict[str, Any]:
    """
    Returns community metrics and full rating distribution (0.5 to 5.0) for a movie.
    """
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT COALESCE(ROUND(AVG(rating), 2), 0.0) AS avg_rating,
               COUNT(rating) AS rating_count
        FROM ratings
        WHERE movie_id = ?;
    """, (movie_id,))
    stats_row = cur.fetchone()
    avg_rating = float(stats_row["avg_rating"]) if stats_row else 0.0
    rating_count = int(stats_row["rating_count"]) if stats_row else 0

    # Rating distribution
    cur.execute("""
        SELECT rating, COUNT(*) as cnt
        FROM ratings
        WHERE movie_id = ?
        GROUP BY rating;
    """, (movie_id,))
    dist_rows = cur.fetchall()
    conn.close()

    distribution = {score / 2.0: 0 for score in range(1, 11)}
    for r in dist_rows:
        distribution[float(r["rating"])] = int(r["cnt"])

    return {
        "avg_rating": avg_rating,
        "rating_count": rating_count,
        "distribution": distribution
    }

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
    Seeds the SQLite database with cleaned movies, users, and ratings.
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
        (int(r["movie_id"]), str(r["title"]), str(r.get("genres", "")), int(r.get("release_year", 0)))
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
