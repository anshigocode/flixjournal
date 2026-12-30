"""
Centralized Configuration and Hyperparameters for Movie Recommendation System.
"""

import os
from pathlib import Path

# Paths
SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "ml-100k"
ML_LATEST_SMALL_DIR = DATA_DIR / "ml-latest-small"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
APP_DIR = PROJECT_ROOT / "app"

# Load .env file manually if exists
ENV_FILE = PROJECT_ROOT / ".env"
if ENV_FILE.exists():
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'").strip('"')
                if k and k not in os.environ:
                    os.environ[k] = v

# Database
DB_PATH = DATA_DIR / "app.db"

# Evaluation results
RESULTS_PATH = DATA_DIR / "results.csv"

# Preprocessing & Sparsity Filtering
MIN_USER_RATINGS = 20
MIN_MOVIE_RATINGS = 10
TRAIN_TEST_SPLIT_RATIO = 0.80
RANDOM_STATE = 42

# Recommendation Hyperparameters
DEFAULT_TOP_N = 10
MIN_RATINGS_FOR_PERSONALIZATION = 5  # Cold-start threshold
MIN_RATINGS_FOR_CF = 5              # Minimum ratings required for CF in Hybrid recommender
HYBRID_ALPHA = 0.65                 # Weight for CF score: alpha*CF + (1-alpha)*Content
TOP_K_NEIGHBORS = 40
SIMILARITY_METRIC = "cosine"        # "cosine" or "pearson"

# SVD Hyperparameters
SVD_N_FACTORS = 50
SVD_N_EPOCHS = 20
SVD_LR = 0.005
SVD_REG = 0.02

# Evaluation Parameters
RELEVANCE_THRESHOLD = 4.0
EVAL_K_LIST = [5, 10, 20]

# Cold-Start Bayesian Weighted Rating Parameters
BAYESIAN_MIN_VOTES = 10

# UI Pagination
PAGE_SIZE = 24

# TMDB Configuration
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p"
TMDB_POSTER_SIZE = "w342"
TMDB_BACKDROP_SIZE = "w1280"
TMDB_MIN_VOTE_COUNT = 50
MIN_YEAR = 1900
MAX_YEAR = 2026
