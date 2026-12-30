"""
Recommender Service module (src/recommender.py).
Provides Top-N recommendation pipeline with:
- Model selection: Hybrid (default), Content-Based, SVD, User-Based CF, Item-Based CF.
- Exclusion of already rated movies.
- Cold-start handling: Bayesian weighted rating (IMDb formula) fallback for users with < 5 ratings.
- Genre filtering, recent release boosting (2024-2026), and robust metadata enrichment.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple, Set
import pandas as pd
import numpy as np

from src import config, db
from src.models import (
    BaseRecommender,
    UserBasedCF,
    ItemBasedCF,
    SVDRecommender,
    ContentBasedRecommender,
    HybridRecommender
)

class RecommenderService:
    """Service orchestrating Top-N recommendations, cold-start fallback, and database integration."""

    def __init__(
        self,
        models_dir: Optional[Path | str] = None,
        db_path: Optional[Path | str] = None,
        min_ratings: int = config.MIN_RATINGS_FOR_PERSONALIZATION
    ):
        self.models_dir = Path(models_dir or config.MODELS_DIR)
        self.db_path = Path(db_path or config.DB_PATH)
        self.min_ratings = min_ratings
        self.models: Dict[str, BaseRecommender] = {}
        self._load_models()

    def _load_models(self) -> None:
        """Loads available trained models from disk."""
        model_files = {
            "hybrid": "hybrid.joblib",
            "svd": "svd.joblib",
            "item_based": "item_cf.joblib",
            "user_based": "user_cf.joblib",
            "content": "content.joblib"
        }
        for key, fname in model_files.items():
            path = self.models_dir / fname
            if path.exists():
                try:
                    self.models[key] = BaseRecommender.load(path)
                except Exception as e:
                    print(f"[WARNING] Could not load model {key} from {path}: {e}")

    def get_bayesian_popular_movies(
        self,
        n: int = config.DEFAULT_TOP_N,
        genre: Optional[str] = None,
        exclude_movie_ids: Optional[Set[int]] = None,
        m: int = config.BAYESIAN_MIN_VOTES
    ) -> pd.DataFrame:
        """
        Calculates Bayesian Weighted Rating (IMDb formula):
        WR = (v / (v + m)) * R + (m / (v + m)) * C
        """
        exclude_set = exclude_movie_ids or set()
        
        conn = db.get_connection(self.db_path)
        query = """
            SELECT m.movie_id, m.title, m.genres, m.release_year, m.poster_url,
                   m.poster_path, m.backdrop_path, m.overview, m.runtime,
                   AVG(r.rating) as avg_rating,
                   COUNT(r.rating) as rating_count
            FROM movies m
            LEFT JOIN ratings r ON m.movie_id = r.movie_id
            GROUP BY m.movie_id
            HAVING rating_count > 0;
        """
        df = pd.read_sql_query(query, conn)
        conn.close()

        cols = ["movie_id", "title", "genres", "release_year", "predicted_rating", "poster_url", "poster_path", "backdrop_path", "overview", "runtime"]
        if df.empty:
            return pd.DataFrame(columns=cols)

        # Exclude movies
        if exclude_set:
            df = df[~df["movie_id"].isin(exclude_set)]

        # Filter by genre if specified
        if genre and genre.strip().lower() != "all":
            df = df[df["genres"].str.contains(genre.strip(), case=False, na=False)]

        if df.empty:
            return pd.DataFrame(columns=cols)

        # Calculate Bayesian components
        C = df["avg_rating"].mean()
        v = df["rating_count"]
        R = df["avg_rating"]

        df["weighted_rating"] = (v / (v + m)) * R + (m / (v + m)) * C
        df["predicted_rating"] = df["weighted_rating"].round(2)

        df = df.sort_values("weighted_rating", ascending=False).head(n)
        avail_cols = [c for c in cols if c in df.columns]
        return df[avail_cols].reset_index(drop=True)

    def get_recommendations(
        self,
        user_id: int,
        model_name: str = "hybrid",
        n: int = config.DEFAULT_TOP_N,
        genre: Optional[str] = None,
        boost_recent: bool = False,
        boost_factor: float = 1.25,
        recent_year_threshold: int = 2024,
        genre_filter: Optional[str] = None
    ) -> Tuple[pd.DataFrame, bool, str]:
        """
        Returns Top-N recommendations for user_id.

        Returns:
            Tuple[pd.DataFrame, bool, str]:
            (recommendations_df, is_fallback, status_message)
        """
        genre = genre or genre_filter
        # Validate model selection
        model_key = model_name.lower().replace("-", "_").replace(" ", "_")
        if "hybrid" in model_key:
            model_key = "hybrid"
        elif "content" in model_key:
            model_key = "content"
        elif "user" in model_key:
            model_key = "user_based"
        elif "item" in model_key:
            model_key = "item_based"
        elif "svd" in model_key:
            model_key = "svd"
        else:
            model_key = "hybrid"

        # Check user's ratings in SQLite (most up to date)
        user_ratings_df = db.get_user_ratings(user_id, self.db_path)
        user_rated_movie_ids = set(user_ratings_df["movie_id"].tolist()) if not user_ratings_df.empty else set()
        num_ratings = len(user_rated_movie_ids)

        # Check cold-start threshold (< min_ratings)
        if num_ratings < self.min_ratings:
            msg = (
                f"User has {num_ratings} ratings (fewer than minimum {self.min_ratings} required for personalized CF). "
                "Serving popular movies ranked by Bayesian weighted rating."
            )
            recs_df = self.get_bayesian_popular_movies(
                n=n,
                genre=genre,
                exclude_movie_ids=user_rated_movie_ids
            )
            return recs_df, True, msg

        # Candidate movies from database
        conn = db.get_connection(self.db_path)
        candidate_query = """
            SELECT movie_id, title, genres, release_year, poster_url,
                   poster_path, backdrop_path, overview, runtime
            FROM movies;
        """
        all_movies_df = pd.read_sql_query(candidate_query, conn)
        conn.close()

        if all_movies_df.empty:
            return pd.DataFrame(), False, "Movie catalog is empty."

        # Filter out already-rated movies
        candidates_df = all_movies_df[~all_movies_df["movie_id"].isin(user_rated_movie_ids)]
        
        # Apply genre filter if requested
        if genre and genre.strip().lower() != "all":
            candidates_df = candidates_df[candidates_df["genres"].str.contains(genre.strip(), case=False, na=False)]

        if candidates_df.empty:
            return pd.DataFrame(), False, "No unseen movies match the criteria."

        # Fetch model, with fallback to SVD or popular if selected model isn't found
        model = self.models.get(model_key)
        if model is None:
            # Try SVD as fallback if hybrid not trained yet
            model = self.models.get("svd")

        if model is None:
            msg = f"Model '{model_name}' not loaded. Falling back to Bayesian weighted ranking."
            recs_df = self.get_bayesian_popular_movies(
                n=n,
                genre=genre,
                exclude_movie_ids=user_rated_movie_ids
            )
            return recs_df, True, msg

        # If user has fresh ratings from SQLite not yet in model's memory, update model's live user mapping
        if user_id not in model.user_ratings_map or len(user_rated_movie_ids) > len(model.user_ratings_map.get(user_id, {})):
            fresh_ratings = dict(zip(user_ratings_df["movie_id"].astype(int), user_ratings_df["rating"].astype(float)))
            model.user_ratings_map[user_id] = fresh_ratings
            if hasattr(model, "user_means"):
                model.user_means[user_id] = float(user_ratings_df["rating"].mean())

        # Predict ratings for candidate movies
        predictions = []
        for _, row in candidates_df.iterrows():
            mid = int(row["movie_id"])
            pred_score = model.predict(user_id, mid)
            if boost_recent:
                yr = int(row["release_year"]) if pd.notnull(row["release_year"]) else 0
                if yr >= recent_year_threshold:
                    pred_score = min(5.0, pred_score * boost_factor)
            predictions.append(round(pred_score, 2))

        candidates_df = candidates_df.copy()
        candidates_df["predicted_rating"] = predictions
        
        # Sort descending by predicted rating
        recs_df = candidates_df.sort_values("predicted_rating", ascending=False).head(n).reset_index(drop=True)
        
        cols = ["movie_id", "title", "genres", "release_year", "predicted_rating", "poster_url", "poster_path", "backdrop_path", "overview", "runtime"]
        avail_cols = [c for c in cols if c in recs_df.columns]
        msg = f"Generated top-{len(recs_df)} recommendations using {model.name}."
        return recs_df[avail_cols], False, msg
