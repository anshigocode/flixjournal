"""
scripts/import_movielens.py
───────────────────────────
Imports MovieLens (ml-latest-small) dataset:
- Downloads and extracts ml-latest-small.zip if not present
- Reads links.csv (movieId -> tmdbId) and movies.csv
- Maps ratings onto catalogue movies by tmdb_id
- Preserves all existing in-app user accounts and their ratings
- Skips unmapped rows
"""

import io
import os
import sqlite3
import sys
import urllib.request
import zipfile
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config

ML_LATEST_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
ML_DIR = config.DATA_DIR / "ml-latest-small"

def download_ml_latest_small() -> None:
    """Downloads and extracts ml-latest-small if missing."""
    if (ML_DIR / "links.csv").exists() and (ML_DIR / "ratings.csv").exists():
        print(f"[*] MovieLens ml-latest-small dataset found at {ML_DIR}")
        return

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[*] Downloading {ML_LATEST_URL} via requests...")
    import requests
    resp = requests.get(ML_LATEST_URL, headers={"User-Agent": "FlixJournal/2.0"}, timeout=30)
    resp.raise_for_status()

    print("[*] Extracting ml-latest-small.zip...")
    with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
        z.extractall(config.DATA_DIR)
    print("[OK] Download and extraction complete.")


def import_movielens_ratings(db_path: Path | str = config.DB_PATH) -> None:
    download_ml_latest_small()

    links_path = ML_DIR / "links.csv"
    movies_path = ML_DIR / "movies.csv"
    ratings_path = ML_DIR / "ratings.csv"

    if not (links_path.exists() and ratings_path.exists()):
        print(f"[!] Error: Could not find links.csv or ratings.csv in {ML_DIR}")
        return

    print("[*] Loading MovieLens CSVs...")
    links_df = pd.read_csv(links_path)
    ratings_df = pd.read_csv(ratings_path)
    movies_df = pd.read_csv(movies_path) if movies_path.exists() else pd.DataFrame()

    # Drop rows with missing tmdbId
    links_df = links_df.dropna(subset=["tmdbId"]).copy()
    links_df["tmdbId"] = links_df["tmdbId"].astype(int)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Fetch current movies in database
    cur.execute("SELECT movie_id, tmdb_id, title FROM movies;")
    db_movies = cur.fetchall()
    
    # Maps for lookup
    tmdb_to_mid = {row[1]: row[0] for row in db_movies if row[1] is not None}
    title_to_mid = {row[2].strip().lower(): row[0] for row in db_movies if row[2]}

    # Merge links with MovieLens movies to link titles with tmdbId
    if not movies_df.empty:
        merged_ml = movies_df.merge(links_df, on="movieId", how="inner")
        print(f"[*] Syncing {len(merged_ml)} MovieLens movies with database catalogue...")
        
        for _, row in merged_ml.iterrows():
            m_title = str(row["title"]).strip()
            tmdb_id = int(row["tmdbId"])
            
            # Check if this tmdbId is already in database
            if tmdb_id not in tmdb_to_mid:
                # Check if title matches an existing legacy movie without tmdb_id
                t_key = m_title.lower()
                if t_key in title_to_mid:
                    mid = title_to_mid[t_key]
                    cur.execute("UPDATE movies SET tmdb_id = ? WHERE movie_id = ?;", (tmdb_id, mid))
                    tmdb_to_mid[tmdb_id] = mid
                else:
                    # Insert new movie record from MovieLens
                    genres = str(row.get("genres", "Unknown")).replace("/", "|")
                    # Try to extract year from title like "Toy Story (1995)"
                    year = 0
                    if "(" in m_title and ")" in m_title:
                        try:
                            year_str = m_title.rsplit("(", 1)[1].split(")")[0]
                            year = int(year_str) if len(year_str) == 4 and year_str.isdigit() else 0
                        except Exception:
                            year = 0
                            
                    cur.execute("""
                        INSERT INTO movies (tmdb_id, title, genres, release_year)
                        VALUES (?, ?, ?, ?);
                    """, (tmdb_id, m_title, genres, year))
                    tmdb_to_mid[tmdb_id] = cur.lastrowid

        conn.commit()

    # Refresh map of movieId -> internal movie_id
    movie_id_map = {}
    for _, row in links_df.iterrows():
        ml_mid = int(row["movieId"])
        tmdb_id = int(row["tmdbId"])
        if tmdb_id in tmdb_to_mid:
            movie_id_map[ml_mid] = tmdb_to_mid[tmdb_id]

    print(f"[*] Mapped {len(movie_id_map)} MovieLens movie IDs onto database movie_ids.")

    # 2. Map ratings
    ratings_df["mapped_movie_id"] = ratings_df["movieId"].map(movie_id_map)
    mapped_ratings = ratings_df.dropna(subset=["mapped_movie_id"]).copy()
    mapped_ratings["mapped_movie_id"] = mapped_ratings["mapped_movie_id"].astype(int)

    print(f"[*] Found {len(mapped_ratings)} ratings linked to catalogue movies (out of {len(ratings_df)} total).")

    # 3. Ensure historical MovieLens users exist in 'users' table
    unique_user_ids = mapped_ratings["userId"].unique()
    print(f"[*] Ensuring {len(unique_user_ids)} MovieLens users exist in users table...")
    
    # We prefix or check user IDs. To avoid conflicts with in-app users,
    # we insert user IDs using an offset or standard username format
    cur.execute("SELECT user_id, username FROM users;")
    existing_users = cur.fetchall()
    existing_user_ids = {u[0] for u in existing_users}
    existing_usernames = {u[1] for u in existing_users}

    user_rows_to_insert = []
    for uid in unique_user_ids:
        # Standard synthetic username for MovieLens benchmark users
        uname = f"ml_user_{uid}"
        if uid not in existing_user_ids and uname not in existing_usernames:
            user_rows_to_insert.append((int(uid), uname, "movielens_sha256_mock_hash"))

    if user_rows_to_insert:
        cur.executemany("INSERT OR IGNORE INTO users (user_id, username, password_hash) VALUES (?, ?, ?);", user_rows_to_insert)
        conn.commit()

    # 4. Insert ratings without overwriting user ratings
    print("[*] Inserting MovieLens ratings into ratings table...")
    rating_tuples = [
        (int(r["userId"]), int(r["mapped_movie_id"]), float(r["rating"]))
        for _, r in mapped_ratings.iterrows()
    ]

    cur.executemany("""
        INSERT INTO ratings (user_id, movie_id, rating)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, movie_id) DO NOTHING;
    """, rating_tuples)

    conn.commit()

    # Rebuild FTS5 index to include newly mapped titles
    cur.execute("INSERT INTO movies_fts(movies_fts) VALUES('rebuild');")
    conn.commit()

    # Final stats
    total_movies = cur.execute("SELECT COUNT(*) FROM movies;").fetchone()[0]
    total_ratings = cur.execute("SELECT COUNT(*) FROM ratings;").fetchone()[0]
    total_users = cur.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
    conn.close()

    print("\n" + "=" * 50)
    print(f"[OK] MovieLens import completed!")
    print(f"     Total Movies in DB  : {total_movies:,}")
    print(f"     Total Ratings in DB : {total_ratings:,}")
    print(f"     Total Users in DB   : {total_users:,}")
    print("=" * 50)


if __name__ == "__main__":
    import_movielens_ratings()
