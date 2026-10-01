"""
Centralized Configuration and Hyperparameters for Movie Recommendation System.
"""

from pathlib import Path

# Paths
SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "ml-100k"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
APP_DIR = PROJECT_ROOT / "app"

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
TOP_K_NEIGHBORS = 40
SIMILARITY_METRIC = "cosine"  # "cosine" or "pearson"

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
