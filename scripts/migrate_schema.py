"""
scripts/migrate_schema.py
─────────────────────────
Idempotent, non-destructive schema migration for FlixJournal.
- Adds TMDB columns to movies table
- Creates FTS5 full-text search table for movies
- Adds performance indexes
- Creates reviews and review_likes tables
- Preserves all existing users and ratings
"""

import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, db

def migrate_database(db_path: Path | str = config.DB_PATH) -> None:
    db_file = Path(db_path)
    if not db_file.exists():
        print(f"[*] Initializing new database at {db_file}...")
        db.init_db(db_file)

    conn = sqlite3.connect(db_file)
    cur = conn.cursor()

    print(f"[*] Running schema migration on {db_file}...")

    # 1. Inspect existing columns in 'movies'
    cur.execute("PRAGMA table_info(movies);")
    existing_cols = {row[1] for row in cur.fetchall()}

    columns_to_add = [
        ("tmdb_id", "INTEGER UNIQUE"),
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

    for col_name, col_def in columns_to_add:
        if col_name not in existing_cols:
            print(f"  + Adding column 'movies.{col_name}'...")
            try:
                cur.execute(f"ALTER TABLE movies ADD COLUMN {col_name} {col_def};")
            except Exception as e:
                # SQLite doesn't allow adding UNIQUE directly in ALTER TABLE in older versions
                if "UNIQUE" in col_def:
                    cur.execute(f"ALTER TABLE movies ADD COLUMN {col_name} INTEGER;")
                else:
                    raise e

    # 2. Add performance indexes
    print("  + Creating indexes...")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_movies_tmdb_id ON movies(tmdb_id) WHERE tmdb_id IS NOT NULL;")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(release_year);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_movies_popularity ON movies(popularity DESC);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_movies_genres ON movies(genres);")

    # 3. Setup FTS5 Full-Text Search
    print("  + Setting up FTS5 search index...")
    cur.execute("DROP TABLE IF EXISTS movies_fts;")
    cur.execute("""
        CREATE VIRTUAL TABLE movies_fts USING fts5(
            title,
            original_title,
            director,
            keywords,
            content='movies',
            content_rowid='movie_id'
        );
    """)

    # Populate FTS5 table using rebuild
    cur.execute("INSERT INTO movies_fts(movies_fts) VALUES('rebuild');")

    # Triggers to keep FTS in sync
    cur.execute("DROP TRIGGER IF EXISTS movies_ai;")
    cur.execute("""
        CREATE TRIGGER movies_ai AFTER INSERT ON movies BEGIN
            INSERT INTO movies_fts(rowid, title, original_title, director, keywords)
            VALUES (new.movie_id, COALESCE(new.title, ''), COALESCE(new.original_title, ''), COALESCE(new.director, ''), COALESCE(new.keywords, ''));
        END;
    """)

    cur.execute("DROP TRIGGER IF EXISTS movies_ad;")
    cur.execute("""
        CREATE TRIGGER movies_ad AFTER DELETE ON movies BEGIN
            INSERT INTO movies_fts(movies_fts, rowid, title, original_title, director, keywords)
            VALUES ('delete', old.movie_id, old.title, old.original_title, old.director, old.keywords);
        END;
    """)

    cur.execute("DROP TRIGGER IF EXISTS movies_au;")
    cur.execute("""
        CREATE TRIGGER movies_au AFTER UPDATE ON movies BEGIN
            INSERT INTO movies_fts(movies_fts, rowid, title, original_title, director, keywords)
            VALUES ('delete', old.movie_id, old.title, old.original_title, old.director, old.keywords);
            INSERT INTO movies_fts(rowid, title, original_title, director, keywords)
            VALUES (new.movie_id, COALESCE(new.title, ''), COALESCE(new.original_title, ''), COALESCE(new.director, ''), COALESCE(new.keywords, ''));
        END;
    """)

    # 4. Create Reviews table
    print("  + Creating reviews table...")
    cur.execute("""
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
    cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(movie_id, created_at DESC);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id, created_at DESC);")

    # 5. Create Review Likes table
    print("  + Creating review_likes table...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS review_likes (
            user_id INTEGER NOT NULL,
            review_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_id, review_id),
            FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY(review_id) REFERENCES reviews(review_id) ON DELETE CASCADE
        );
    """)

    conn.commit()
    conn.close()
    print("[OK] Migration completed successfully.")

if __name__ == "__main__":
    migrate_database()
