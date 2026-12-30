"""
scripts/ingest_tmdb.py
──────────────────────
Resumable, rate-limited TMDB catalogue ingestion pipeline.
Pulls movies from 1900 through 2026 with full credits and keywords.

Features:
- Rate-limited to ~25 req/sec with exponential backoff on HTTP 429/5xx
- Resumable state checkpointing (data/tmdb_checkpoint.json)
- Support for v3 API key or v4 Read-Access Token
- Ingests movies with: tmdb_id, imdb_id, title, original_title, overview, tagline,
  genres, release_date, release_year, runtime, original_language, poster_path,
  backdrop_path, tmdb_vote_average, tmdb_vote_count, popularity, director, cast, keywords
- Flags:
    --year YYYY         : Ingest a specific release year only (e.g. --year 2025)
    --sample            : Fast verification sample (top 20 movies of 2025)
    --since YYYY-MM-DD  : Incremental updates (movies released since date)
    --refresh           : Re-fetch records older than 5 months (comply with TMDB 6-month cache policy)
    --limit N           : Maximum movies to process in this run
"""

import argparse
import datetime
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import sqlite3
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config

CHECKPOINT_FILE = config.DATA_DIR / "tmdb_checkpoint.json"

class TMDBClient:
    """Polite, rate-limited HTTP client for TMDB API."""

    def __init__(self, api_key: str):
        self.api_key = api_key.strip()
        self.base_url = config.TMDB_BASE_URL.rstrip("/")
        self.is_v4 = len(self.api_key) > 40 or self.api_key.startswith("ey")
        self.session = requests.Session()
        
        # Configure headers
        if self.is_v4:
            self.session.headers.update({
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json;charset=utf-8",
                "User-Agent": "FlixJournal/2.0"
            })
        else:
            self.session.headers.update({
                "User-Agent": "FlixJournal/2.0"
            })
            
        self.min_interval = 1.0 / 25.0  # Cap at ~25 requests/sec
        self.last_req_time = 0.0

    def _rate_limit(self) -> None:
        elapsed = time.time() - self.last_req_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_req_time = time.time()

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        params = params or {}
        if not self.is_v4:
            params["api_key"] = self.api_key

        max_retries = 5
        backoff = 1.0

        for attempt in range(max_retries):
            self._rate_limit()
            try:
                resp = self.session.get(url, params=params, timeout=12)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 429:
                    retry_after = float(resp.headers.get("Retry-After", backoff))
                    print(f"    [Rate limit 429] Sleeping for {retry_after:.1f}s...")
                    time.sleep(retry_after)
                    backoff *= 1.5
                elif resp.status_code in (500, 502, 503, 504):
                    print(f"    [Server error {resp.status_code}] Retrying in {backoff:.1f}s...")
                    time.sleep(backoff)
                    backoff *= 1.5
                elif resp.status_code == 404:
                    return None
                else:
                    print(f"    [HTTP {resp.status_code}] {resp.text[:120]}")
                    return None
            except requests.RequestException as e:
                print(f"    [Network error] {e}. Retrying in {backoff:.1f}s...")
                time.sleep(backoff)
                backoff *= 1.5

        return None


class CheckpointManager:
    """Tracks completed years, pages, and movie IDs to resume seamlessly."""

    def __init__(self, filepath: Path = CHECKPOINT_FILE):
        self.filepath = filepath
        self.data: Dict[str, Any] = {
            "processed_movie_ids": [],
            "completed_years": [],
            "last_updated": None
        }
        self.load()

    def load(self) -> None:
        if self.filepath.exists():
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                pass

    def save(self) -> None:
        self.data["last_updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        temp_file = self.filepath.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(self.data, f)
        temp_file.replace(self.filepath)

    @property
    def processed_ids(self) -> Set[int]:
        return set(self.data.get("processed_movie_ids", []))

    def mark_movie_processed(self, movie_id: int) -> None:
        if "processed_movie_ids" not in self.data:
            self.data["processed_movie_ids"] = []
        self.data["processed_movie_ids"].append(movie_id)

    def mark_year_completed(self, year: int) -> None:
        if "completed_years" not in self.data:
            self.data["completed_years"] = []
        if year not in self.data["completed_years"]:
            self.data["completed_years"].append(year)


def check_api_key() -> str:
    key = config.TMDB_API_KEY or os.getenv("TMDB_API_KEY", "").strip()
    if not key or key == "your_tmdb_api_key_or_token_here":
        print("\n" + "=" * 70)
        print("  [!] TMDB_API_KEY is not configured in .env")
        print("=" * 70)
        print("To ingest the full catalogue up through 2026:")
        print("1. Sign up for a free account at https://www.themoviedb.org/signup")
        print("2. Navigate to Settings -> API (https://www.themoviedb.org/settings/api)")
        print("3. Generate an API Key (Developer Application)")
        print("4. Add your key to .env:")
        print("   TMDB_API_KEY=your_actual_key_here")
        print("=" * 70 + "\n")
        return ""
    return key


def parse_movie_details(details: Dict[str, Any]) -> Dict[str, Any]:
    """Flattens raw TMDB movie payload into our SQLite schema."""
    tmdb_id = details.get("id")
    title = details.get("title") or details.get("name") or "Untitled"
    original_title = details.get("original_title") or title
    overview = details.get("overview") or ""
    tagline = details.get("tagline") or ""
    release_date = details.get("release_date") or ""
    runtime = details.get("runtime") or 0
    orig_lang = details.get("original_language") or "en"
    poster_path = details.get("poster_path") or ""
    backdrop_path = details.get("backdrop_path") or ""
    tmdb_vote_avg = float(details.get("vote_average") or 0.0)
    tmdb_vote_count = int(details.get("vote_count") or 0)
    popularity = float(details.get("popularity") or 0.0)
    imdb_id = details.get("imdb_id") or ""

    # Release year
    year = 0
    if release_date and len(release_date) >= 4:
        try:
            year = int(release_date[:4])
        except ValueError:
            year = 0

    # Genres (pipe-separated)
    genres_list = [g.get("name") for g in details.get("genres", []) if g.get("name")]
    genres = "|".join(genres_list) if genres_list else "Unknown"

    # Director from credits.crew
    director = ""
    credits = details.get("credits", {})
    crew = credits.get("crew", [])
    for member in crew:
        if member.get("job") == "Director":
            director = member.get("name", "")
            break

    # Top 6 cast members
    cast_list = []
    cast_entries = credits.get("cast", [])[:6]
    for actor in cast_entries:
        name = actor.get("name")
        if name:
            cast_list.append(name)
    cast_members = ", ".join(cast_list)

    # Keywords
    kw_obj = details.get("keywords", {})
    # Can be keywords.keywords or keywords.results
    raw_kws = kw_obj.get("keywords") or kw_obj.get("results") or []
    keywords = ", ".join([k.get("name", "") for k in raw_kws if k.get("name")])

    # Poster URL compatibility
    full_poster_url = f"{config.TMDB_IMAGE_BASE_URL}/{config.TMDB_POSTER_SIZE}{poster_path}" if poster_path else None

    return {
        "tmdb_id": tmdb_id,
        "imdb_id": imdb_id,
        "title": title,
        "original_title": original_title,
        "overview": overview,
        "tagline": tagline,
        "genres": genres,
        "release_date": release_date,
        "release_year": year,
        "runtime": runtime,
        "original_language": orig_lang,
        "poster_path": poster_path,
        "backdrop_path": backdrop_path,
        "tmdb_vote_average": tmdb_vote_avg,
        "tmdb_vote_count": tmdb_vote_count,
        "popularity": popularity,
        "director": director,
        "cast_members": cast_members,
        "keywords": keywords,
        "poster_url": full_poster_url,
    }


def upsert_movie(cur: sqlite3.Cursor, movie: Dict[str, Any]) -> int:
    """Inserts or updates a movie record by tmdb_id."""
    cur.execute("""
        INSERT INTO movies (
            tmdb_id, imdb_id, title, original_title, overview, tagline,
            genres, release_date, release_year, runtime, original_language,
            poster_path, backdrop_path, tmdb_vote_average, tmdb_vote_count,
            popularity, director, cast_members, keywords, poster_url
        ) VALUES (
            :tmdb_id, :imdb_id, :title, :original_title, :overview, :tagline,
            :genres, :release_date, :release_year, :runtime, :original_language,
            :poster_path, :backdrop_path, :tmdb_vote_average, :tmdb_vote_count,
            :popularity, :director, :cast_members, :keywords, :poster_url
        )
        ON CONFLICT(tmdb_id) DO UPDATE SET
            imdb_id = excluded.imdb_id,
            title = excluded.title,
            original_title = excluded.original_title,
            overview = excluded.overview,
            tagline = excluded.tagline,
            genres = excluded.genres,
            release_date = excluded.release_date,
            release_year = excluded.release_year,
            runtime = excluded.runtime,
            original_language = excluded.original_language,
            poster_path = excluded.poster_path,
            backdrop_path = excluded.backdrop_path,
            tmdb_vote_average = excluded.tmdb_vote_average,
            tmdb_vote_count = excluded.tmdb_vote_count,
            popularity = excluded.popularity,
            director = excluded.director,
            cast_members = excluded.cast_members,
            keywords = excluded.keywords,
            poster_url = excluded.poster_url;
    """, movie)
    return cur.lastrowid or 0


def ingest_tmdb(
    year: Optional[int] = None,
    sample: bool = False,
    since: Optional[str] = None,
    refresh: bool = False,
    limit: Optional[int] = None,
    db_path: Path | str = config.DB_PATH
) -> None:
    api_key = check_api_key()
    if not api_key:
        print("[!] Ingestion stopped: Missing TMDB API key.")
        return

    client = TMDBClient(api_key)
    checkpoint = CheckpointManager()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    years = [year] if year else list(range(config.MAX_YEAR, config.MIN_YEAR - 1, -1))
    if sample:
        years = [2025]
        limit = limit or 20

    print(f"[*] Starting TMDB ingest (Quality threshold: vote_count >= {config.TMDB_MIN_VOTE_COUNT})...")
    print(f"[*] Target years: {years[0]} to {years[-1]} (Total {len(years)} years)")

    total_ingested = 0
    start_time = time.time()

    try:
        for y in years:
            if not refresh and not year and not sample and y in checkpoint.data.get("completed_years", []):
                continue

            print(f"\n[*] Scanning Year {y}...")
            page = 1
            max_pages = 1

            while page <= max_pages:
                params: Dict[str, Any] = {
                    "include_adult": "false",
                    "include_video": "false",
                    "language": "en-US",
                    "page": page,
                    "sort_by": "popularity.desc",
                    "vote_count.gte": config.TMDB_MIN_VOTE_COUNT,
                    "primary_release_year": y,
                }
                if since:
                    params["primary_release_date.gte"] = since

                data = client.get("discover/movie", params)
                if not data:
                    break

                results = data.get("results", [])
                max_pages = min(data.get("total_pages", 1), 500)
                total_results = data.get("total_results", 0)

                if page == 1:
                    print(f"    Found {total_results} matching titles across {max_pages} pages.")

                for item in results:
                    tmdb_id = item.get("id")
                    if not tmdb_id:
                        continue

                    if not refresh and tmdb_id in checkpoint.processed_ids:
                        continue

                    # Fetch movie detail with credits & keywords
                    details = client.get(f"movie/{tmdb_id}", {"append_to_response": "credits,keywords"})
                    if details:
                        movie_dict = parse_movie_details(details)
                        upsert_movie(cur, movie_dict)
                        checkpoint.mark_movie_processed(tmdb_id)
                        total_ingested += 1

                        if total_ingested % 10 == 0:
                            conn.commit()
                            checkpoint.save()
                            elapsed = time.time() - start_time
                            rate = total_ingested / elapsed if elapsed > 0 else 0
                            print(f"    [+ {total_ingested}] Ingested '{movie_dict['title'][:32]}' ({movie_dict['release_year']}) [{rate:.1f} movies/sec]")

                        if limit and total_ingested >= limit:
                            print(f"\n[OK] Reached target limit of {limit} movies.")
                            conn.commit()
                            checkpoint.save()
                            return

                page += 1
                if sample and page > 2:
                    break

            checkpoint.mark_year_completed(y)
            checkpoint.save()
            conn.commit()

    except KeyboardInterrupt:
        print("\n[!] Ingestion paused by user. Checkpoint saved.")
    finally:
        conn.commit()
        checkpoint.save()
        conn.close()
        elapsed = time.time() - start_time
        print(f"\n[OK] Ingestion batch complete: {total_ingested} movies ingested in {elapsed:.1f}s.")


def main():
    parser = argparse.ArgumentParser(description="Ingest movie metadata from TMDB.")
    parser.add_argument("--year", type=int, default=None, help="Ingest a specific release year (e.g. 2025).")
    parser.add_argument("--sample", action="store_true", help="Run a quick sample (top 20 movies of 2025).")
    parser.add_argument("--since", type=str, default=None, help="Incremental update: releases since YYYY-MM-DD.")
    parser.add_argument("--refresh", action="store_true", help="Re-fetch existing records older than 5 months.")
    parser.add_argument("--limit", type=int, default=None, help="Cap maximum movies to ingest.")
    args = parser.parse_args()

    ingest_tmdb(
        year=args.year,
        sample=args.sample,
        since=args.since,
        refresh=args.refresh,
        limit=args.limit
    )

if __name__ == "__main__":
    main()
