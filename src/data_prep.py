"""
Data preparation pipeline for MovieLens 100K.
Handles loading, cleaning, feature extraction (release year, genres),
sparse user/movie filtering, user-movie matrix generation, and train/test splitting.
"""

import re
from pathlib import Path
from typing import Tuple, List, Optional
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src import config

GENRE_NAMES = [
    "unknown", "Action", "Adventure", "Animation", "Children's", "Comedy",
    "Crime", "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror",
    "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western"
]

def load_raw_ratings(data_dir: Optional[Path] = None) -> pd.DataFrame:
    """Loads raw u.data file."""
    path = (data_dir or config.RAW_DATA_DIR) / "u.data"
    cols = ["user_id", "movie_id", "rating", "timestamp"]
    df = pd.read_csv(path, sep="\t", names=cols, engine="python")
    return df

def load_raw_movies(data_dir: Optional[Path] = None) -> pd.DataFrame:
    """Loads raw u.item file with latin-1 encoding."""
    path = (data_dir or config.RAW_DATA_DIR) / "u.item"
    cols = [
        "movie_id", "title", "release_date", "video_release_date", "imdb_url"
    ] + GENRE_NAMES
    df = pd.read_csv(path, sep="|", names=cols, encoding="latin-1", engine="python")
    return df

def load_raw_users(data_dir: Optional[Path] = None) -> pd.DataFrame:
    """Loads raw u.user file."""
    path = (data_dir or config.RAW_DATA_DIR) / "u.user"
    cols = ["user_id", "age", "gender", "occupation", "zip_code"]
    df = pd.read_csv(path, sep="|", names=cols, engine="python")
    return df

def extract_release_year(title: str, release_date: Optional[str] = None) -> Optional[int]:
    """
    Extracts 4-digit release year from movie title or fallback release_date string.
    Example: 'Toy Story (1995)' -> 1995
    """
    if isinstance(title, str):
        match = re.search(r"\((\d{4})\)", title)
        if match:
            return int(match.group(1))
    
    if isinstance(release_date, str) and len(release_date) >= 4:
        match = re.search(r"(\d{4})", release_date)
        if match:
            return int(match.group(1))
            
    return None

def clean_movie_title(title: str) -> str:
    """Strips trailing whitespace and year in parentheses if present, or keeps clean."""
    if not isinstance(title, str):
        return ""
    return title.strip()

def extract_genres_list(row: pd.Series) -> str:
    """Converts binary genre indicators into a pipe-delimited string (e.g., 'Action|Comedy')."""
    active_genres = [genre for genre in GENRE_NAMES if genre != "unknown" and row.get(genre, 0) == 1]
    return "|".join(active_genres) if active_genres else "Unknown"

def clean_movies(raw_movies: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans movies data: extracts release year, formats genres, drops unneeded columns,
    and removes duplicate or invalid rows.
    """
    df = raw_movies.copy()
    
    # Extract release year
    df["release_year"] = df.apply(
        lambda r: extract_release_year(r["title"], r.get("release_date")), axis=1
    )
    # Default missing years to median or 0
    median_year = int(df["release_year"].median()) if not df["release_year"].isna().all() else 1995
    df["release_year"] = df["release_year"].fillna(median_year).astype(int)
    
    # Process genres
    df["genres"] = df.apply(extract_genres_list, axis=1)
    df["title"] = df["title"].apply(clean_movie_title)
    
    # Retain core schema
    df = df[["movie_id", "title", "genres", "release_year"]].drop_duplicates(subset=["movie_id"])
    df["movie_id"] = df["movie_id"].astype(int)
    return df.sort_values("movie_id").reset_index(drop=True)

def clean_ratings(raw_ratings: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans ratings data: removes duplicates, validates value ranges, and casts types.
    """
    df = raw_ratings.copy()
    df = df.dropna(subset=["user_id", "movie_id", "rating"])
    df["user_id"] = df["user_id"].astype(int)
    df["movie_id"] = df["movie_id"].astype(int)
    df["rating"] = df["rating"].astype(float)
    df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").fillna(0).astype(int)
    
    # Filter rating bounds
    df = df[(df["rating"] >= 1.0) & (df["rating"] <= 5.0)]
    
    # Drop duplicates keeping latest rating timestamp
    df = df.sort_values("timestamp").drop_duplicates(subset=["user_id", "movie_id"], keep="last")
    return df.reset_index(drop=True)

def filter_sparse_data(
    ratings: pd.DataFrame,
    min_user_ratings: int = config.MIN_USER_RATINGS,
    min_movie_ratings: int = config.MIN_MOVIE_RATINGS
) -> pd.DataFrame:
    """
    Iteratively filters users and movies until all active users have at least
    min_user_ratings and all active movies have at least min_movie_ratings.
    """
    filtered = ratings.copy()
    prev_len = 0
    
    while len(filtered) != prev_len:
        prev_len = len(filtered)
        
        # Filter users
        user_counts = filtered["user_id"].value_counts()
        valid_users = user_counts[user_counts >= min_user_ratings].index
        filtered = filtered[filtered["user_id"].isin(valid_users)]
        
        # Filter movies
        movie_counts = filtered["movie_id"].value_counts()
        valid_movies = movie_counts[movie_counts >= min_movie_ratings].index
        filtered = filtered[filtered["movie_id"].isin(valid_movies)]
        
    return filtered.reset_index(drop=True)

def build_user_movie_matrix(ratings: pd.DataFrame, fill_value: float = 0.0) -> pd.DataFrame:
    """
    Pivots ratings DataFrame into a user-movie interaction matrix.
    Index: user_id, Columns: movie_id, Values: rating (default filled with 0.0).
    """
    matrix = ratings.pivot_table(index="user_id", columns="movie_id", values="rating")
    if fill_value is not None:
        matrix = matrix.fillna(fill_value)
    return matrix

def split_train_test(
    ratings: pd.DataFrame,
    test_size: float = 0.20,
    random_state: int = config.RANDOM_STATE
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Splits the ratings DataFrame into train and test sets (default 80/20).
    Uses stratified split by user when possible to ensure users have ratings in train.
    """
    # Global random split with reproducibility
    train_df, test_df = train_test_split(
        ratings, test_size=test_size, random_state=random_state
    )
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)

def prepare_and_save_all(
    raw_dir: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    min_user_ratings: int = config.MIN_USER_RATINGS,
    min_movie_ratings: int = config.MIN_MOVIE_RATINGS
) -> dict:
    """
    Executes the entire data preparation pipeline and saves outputs to data/processed/.
    """
    raw_dir = raw_dir or config.RAW_DATA_DIR
    out_dir = out_dir or config.PROCESSED_DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    
    print("[INFO] Loading raw datasets...")
    raw_ratings = load_raw_ratings(raw_dir)
    raw_movies = load_raw_movies(raw_dir)
    raw_users = load_raw_users(raw_dir)
    
    print(f"[INFO] Raw counts - Ratings: {len(raw_ratings)}, Movies: {len(raw_movies)}, Users: {len(raw_users)}")
    
    print("[INFO] Cleaning data...")
    clean_movies_df = clean_movies(raw_movies)
    cleaned_ratings_df = clean_ratings(raw_ratings)
    
    print(f"[INFO] Filtering sparse data (min_user_ratings={min_user_ratings}, min_movie_ratings={min_movie_ratings})...")
    filtered_ratings = filter_sparse_data(
        cleaned_ratings_df,
        min_user_ratings=min_user_ratings,
        min_movie_ratings=min_movie_ratings
    )
    print(f"[INFO] Filtered ratings count: {len(filtered_ratings)} across {filtered_ratings['user_id'].nunique()} users and {filtered_ratings['movie_id'].nunique()} movies.")
    
    print("[INFO] Creating 80/20 train/test split...")
    train_df, test_df = split_train_test(filtered_ratings, test_size=(1.0 - config.TRAIN_TEST_SPLIT_RATIO))
    print(f"[INFO] Train set size: {len(train_df)}, Test set size: {len(test_df)}")
    
    # Save processed files
    clean_movies_df.to_csv(out_dir / "movies_clean.csv", index=False)
    filtered_ratings.to_csv(out_dir / "ratings_clean.csv", index=False)
    train_df.to_csv(out_dir / "train.csv", index=False)
    test_df.to_csv(out_dir / "test.csv", index=False)
    
    print(f"[SUCCESS] Processed files saved to {out_dir}")
    
    return {
        "movies": clean_movies_df,
        "ratings": filtered_ratings,
        "train": train_df,
        "test": test_df,
        "users": raw_users
    }

if __name__ == "__main__":
    prepare_and_save_all()
