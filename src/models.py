"""
Collaborative Filtering Models: User-Based CF, Item-Based CF, and SVD Matrix Factorization.
All models inherit from BaseRecommender, exposing fit(), predict(user_id, movie_id),
recommend(user_id, n), and serialization helpers via joblib.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any, Set
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics.pairwise import cosine_similarity

from src import config

class BaseRecommender(ABC):
    """Abstract base class for all collaborative filtering recommendation models."""
    
    def __init__(self, name: str):
        self.name = name
        self.global_mean: float = 3.5
        self.user_ratings_map: Dict[int, Dict[int, float]] = {}
        self.all_movie_ids: Set[int] = set()
        self.all_user_ids: Set[int] = set()

    @abstractmethod
    def fit(self, train_df: pd.DataFrame) -> "BaseRecommender":
        """Fits the model on the training ratings DataFrame (columns: user_id, movie_id, rating)."""
        pass

    @abstractmethod
    def predict(self, user_id: int, movie_id: int) -> float:
        """Predicts rating for a specific user and movie. Clamped to [1.0, 5.0]."""
        pass

    def recommend(
        self,
        user_id: int,
        n: int = config.DEFAULT_TOP_N,
        candidate_movie_ids: Optional[List[int]] = None
    ) -> List[Tuple[int, float]]:
        """
        Recommends top-n unseen movies for user_id.
        Never recommends movies the user has already rated.
        Returns a list of (movie_id, predicted_rating) tuples sorted descending by rating.
        """
        user_rated = set(self.user_ratings_map.get(user_id, {}).keys())
        
        if candidate_movie_ids is not None:
            candidates = [m for m in candidate_movie_ids if m not in user_rated]
        else:
            candidates = [m for m in self.all_movie_ids if m not in user_rated]
            
        if not candidates:
            return []

        scores: List[Tuple[int, float]] = []
        for movie_id in candidates:
            pred = self.predict(user_id, movie_id)
            scores.append((movie_id, pred))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:n]

    def save(self, file_path: Path | str) -> None:
        """Saves the fitted model using joblib."""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @classmethod
    def load(cls, file_path: Path | str) -> "BaseRecommender":
        """Loads a saved model from file, resolving any legacy __main__ namespaces."""
        import sys
        import src.models as _models
        main_mod = sys.modules.get("__main__")
        if main_mod:
            for attr in ("BaseRecommender", "UserBasedCF", "ItemBasedCF", "SVDRecommender", "ContentBasedRecommender", "HybridRecommender"):
                if not hasattr(main_mod, attr):
                    setattr(main_mod, attr, getattr(_models, attr, None))
        return joblib.load(file_path)


class UserBasedCF(BaseRecommender):
    """
    User-Based Collaborative Filtering using Cosine Similarity on mean-centered ratings
    with Top-K neighbors and weighted average rating prediction.
    """

    def __init__(self, k: int = config.TOP_K_NEIGHBORS):
        super().__init__(name="User-Based CF")
        self.k = k
        self.user_movie_matrix: Optional[pd.DataFrame] = None
        self.user_sim_df: Optional[pd.DataFrame] = None
        self.user_means: Dict[int, float] = {}
        self.movie_means: Dict[int, float] = {}

    def fit(self, train_df: pd.DataFrame) -> "UserBasedCF":
        self.global_mean = float(train_df["rating"].mean())
        self.all_movie_ids = set(train_df["movie_id"].unique())
        self.all_user_ids = set(train_df["user_id"].unique())
        
        # Build user ratings mapping for O(1) exclusion lookup
        self.user_ratings_map = {}
        for uid, group in train_df.groupby("user_id"):
            self.user_ratings_map[int(uid)] = dict(zip(group["movie_id"].astype(int), group["rating"].astype(float)))

        # Compute user & movie means
        self.user_means = train_df.groupby("user_id")["rating"].mean().to_dict()
        self.movie_means = train_df.groupby("movie_id")["rating"].mean().to_dict()

        # Pivot to user-movie matrix
        self.user_movie_matrix = train_df.pivot(index="user_id", columns="movie_id", values="rating")
        
        # Mean center ratings for Pearson/Cosine equivalence
        user_centered = self.user_movie_matrix.sub(pd.Series(self.user_means), axis=0).fillna(0.0)
        
        # Calculate cosine similarity matrix between users
        sim_matrix = cosine_similarity(user_centered.values)
        np.fill_diagonal(sim_matrix, 0.0)  # Self similarity to 0
        
        self.user_sim_df = pd.DataFrame(
            sim_matrix,
            index=self.user_movie_matrix.index,
            columns=self.user_movie_matrix.index
        )
        return self

    def predict(self, user_id: int, movie_id: int) -> float:
        # Fallback if movie or user is unknown to train set
        if user_id not in self.user_means:
            return float(np.clip(self.movie_means.get(movie_id, self.global_mean), 1.0, 5.0))
        if movie_id not in self.movie_means:
            return float(np.clip(self.user_means[user_id], 1.0, 5.0))

        # Check if already rated in matrix
        if self.user_movie_matrix is not None and user_id in self.user_movie_matrix.index and movie_id in self.user_movie_matrix.columns:
            val = self.user_movie_matrix.loc[user_id, movie_id]
            if pd.notna(val):
                return float(val)

        # Find users who rated this movie
        rated_users = self.user_movie_matrix[movie_id].dropna().index
        if len(rated_users) == 0:
            return float(np.clip(self.user_means[user_id], 1.0, 5.0))

        # Get similarities with these users
        user_sims = self.user_sim_df.loc[user_id, rated_users]
        # Keep positive similarities
        positive_sims = user_sims[user_sims > 0].sort_values(ascending=False).head(self.k)

        if len(positive_sims) == 0:
            return float(np.clip(self.user_means[user_id], 1.0, 5.0))

        # Weighted average of neighbor deviations
        sim_sum = positive_sims.sum()
        sim_users = positive_sims.index
        
        neighbor_ratings = self.user_movie_matrix.loc[sim_users, movie_id]
        neighbor_means = pd.Series([self.user_means[u] for u in sim_users], index=sim_users)
        
        deviations = neighbor_ratings - neighbor_means
        pred = self.user_means[user_id] + (positive_sims * deviations).sum() / sim_sum
        return float(np.clip(pred, 1.0, 5.0))


class ItemBasedCF(BaseRecommender):
    """
    Item-Based Collaborative Filtering using Cosine Similarity on item rating vectors
    with Top-K neighbors and weighted average rating prediction.
    """

    def __init__(self, k: int = config.TOP_K_NEIGHBORS):
        super().__init__(name="Item-Based CF")
        self.k = k
        self.movie_user_matrix: Optional[pd.DataFrame] = None
        self.item_sim_df: Optional[pd.DataFrame] = None
        self.user_means: Dict[int, float] = {}
        self.movie_means: Dict[int, float] = {}

    def fit(self, train_df: pd.DataFrame) -> "ItemBasedCF":
        self.global_mean = float(train_df["rating"].mean())
        self.all_movie_ids = set(train_df["movie_id"].unique())
        self.all_user_ids = set(train_df["user_id"].unique())

        self.user_ratings_map = {}
        for uid, group in train_df.groupby("user_id"):
            self.user_ratings_map[int(uid)] = dict(zip(group["movie_id"].astype(int), group["rating"].astype(float)))

        self.user_means = train_df.groupby("user_id")["rating"].mean().to_dict()
        self.movie_means = train_df.groupby("movie_id")["rating"].mean().to_dict()

        # Movie as rows, users as columns
        self.movie_user_matrix = train_df.pivot(index="movie_id", columns="user_id", values="rating")
        
        # Fill missing ratings with 0.0 for cosine similarity
        item_vectors = self.movie_user_matrix.fillna(0.0)
        sim_matrix = cosine_similarity(item_vectors.values)
        np.fill_diagonal(sim_matrix, 0.0)
        
        self.item_sim_df = pd.DataFrame(
            sim_matrix,
            index=self.movie_user_matrix.index,
            columns=self.movie_user_matrix.index
        )
        return self

    def predict(self, user_id: int, movie_id: int) -> float:
        if movie_id not in self.movie_means:
            return float(np.clip(self.user_means.get(user_id, self.global_mean), 1.0, 5.0))
        if user_id not in self.user_means:
            return float(np.clip(self.movie_means[movie_id], 1.0, 5.0))

        user_ratings = self.user_ratings_map.get(user_id, {})
        if movie_id in user_ratings:
            return float(user_ratings[movie_id])

        if not user_ratings or movie_id not in self.item_sim_df.index:
            return float(np.clip(self.movie_means[movie_id], 1.0, 5.0))

        rated_items = [m for m in user_ratings.keys() if m in self.item_sim_df.columns]
        if not rated_items:
            return float(np.clip(self.movie_means[movie_id], 1.0, 5.0))

        item_sims = self.item_sim_df.loc[movie_id, rated_items]
        positive_sims = item_sims[item_sims > 0].sort_values(ascending=False).head(self.k)

        if len(positive_sims) == 0:
            return float(np.clip(self.movie_means[movie_id], 1.0, 5.0))

        sim_sum = positive_sims.sum()
        ratings_series = pd.Series([user_ratings[m] for m in positive_sims.index], index=positive_sims.index)
        
        pred = (positive_sims * ratings_series).sum() / sim_sum
        return float(np.clip(pred, 1.0, 5.0))


class SVDRecommender(BaseRecommender):
    """
    Matrix Factorization using Surprise SVD (with fallback to Scikit-Learn TruncatedSVD).
    """

    def __init__(
        self,
        n_factors: int = config.SVD_N_FACTORS,
        n_epochs: int = config.SVD_N_EPOCHS,
        lr_all: float = config.SVD_LR,
        reg_all: float = config.SVD_REG,
        random_state: int = config.RANDOM_STATE
    ):
        super().__init__(name="SVD Matrix Factorization")
        self.n_factors = n_factors
        self.n_epochs = n_epochs
        self.lr_all = lr_all
        self.reg_all = reg_all
        self.random_state = random_state
        self.surprise_model: Any = None
        self.is_surprise: bool = False
        
        # Fallback parameters
        self.sklearn_svd: Any = None
        self.user_index_map: Dict[int, int] = {}
        self.movie_index_map: Dict[int, int] = {}
        self.user_means: Dict[int, float] = {}
        self.movie_means: Dict[int, float] = {}

    def fit(self, train_df: pd.DataFrame) -> "SVDRecommender":
        self.global_mean = float(train_df["rating"].mean())
        self.all_movie_ids = set(train_df["movie_id"].unique())
        self.all_user_ids = set(train_df["user_id"].unique())

        self.user_ratings_map = {}
        for uid, group in train_df.groupby("user_id"):
            self.user_ratings_map[int(uid)] = dict(zip(group["movie_id"].astype(int), group["rating"].astype(float)))

        self.user_means = train_df.groupby("user_id")["rating"].mean().to_dict()
        self.movie_means = train_df.groupby("movie_id")["rating"].mean().to_dict()

        try:
            from surprise import Dataset, Reader, SVD
            reader = Reader(rating_scale=(1.0, 5.0))
            data = Dataset.load_from_df(train_df[["user_id", "movie_id", "rating"]], reader)
            trainset = data.build_full_trainset()
            
            svd = SVD(
                n_factors=self.n_factors,
                n_epochs=self.n_epochs,
                lr_all=self.lr_all,
                reg_all=self.reg_all,
                random_state=self.random_state
            )
            svd.fit(trainset)
            self.surprise_model = svd
            self.is_surprise = True
            print("[INFO] SVD trained successfully with scikit-surprise.")
        except Exception as e:
            print(f"[WARNING] Surprise SVD unavailable or failed ({e}). Falling back to Scikit-Learn TruncatedSVD.")
            self._fit_sklearn_fallback(train_df)
            
        return self

    def _fit_sklearn_fallback(self, train_df: pd.DataFrame) -> None:
        from sklearn.decomposition import TruncatedSVD
        
        self.is_surprise = False
        pivot = train_df.pivot(index="user_id", columns="movie_id", values="rating")
        
        self.user_index_map = {uid: i for i, uid in enumerate(pivot.index)}
        self.movie_index_map = {mid: i for i, mid in enumerate(pivot.columns)}
        
        # Demean by user average
        centered = pivot.sub(pivot.mean(axis=1), axis=0).fillna(0.0)
        
        n_components = min(self.n_factors, min(centered.shape) - 1)
        self.sklearn_svd = TruncatedSVD(n_components=n_components, random_state=self.random_state)
        user_factors = self.sklearn_svd.fit_transform(centered.values)
        item_factors = self.sklearn_svd.components_
        
        # Reconstruct approximation
        self.approx_matrix = np.dot(user_factors, item_factors) + pivot.mean(axis=1).values[:, np.newaxis]

    def predict(self, user_id: int, movie_id: int) -> float:
        if self.is_surprise and self.surprise_model is not None:
            pred = self.surprise_model.predict(uid=user_id, iid=movie_id).est
            return float(np.clip(pred, 1.0, 5.0))
            
        # Sklearn fallback prediction
        if user_id in self.user_index_map and movie_id in self.movie_index_map:
            u_idx = self.user_index_map[user_id]
            m_idx = self.movie_index_map[movie_id]
            pred = self.approx_matrix[u_idx, m_idx]
            return float(np.clip(pred, 1.0, 5.0))
            
        # Fallback to mean
        fallback = self.user_means.get(user_id, self.movie_means.get(movie_id, self.global_mean))
        return float(np.clip(fallback, 1.0, 5.0))


class ContentBasedRecommender(BaseRecommender):
    """
    Content-Based Recommender using TF-IDF vectorization over metadata:
    title, genres, keywords, director, cast_members, and overview.
    Uses sparse cosine similarity between the candidate movie vectors
    and the user's rating-weighted preference profile vector.
    """
    def __init__(self, max_features: int = 10000):
        super().__init__(name="Content-Based")
        self.max_features = max_features
        self.vectorizer = None
        self.tfidf_matrix = None
        self.movie_id_to_idx: Dict[int, int] = {}
        self.idx_to_movie_id: Dict[int, int] = {}
        self.movie_release_years: Dict[int, int] = {}
        self.movie_means: Dict[int, float] = {}

    def fit(self, train_df: pd.DataFrame, movies_df: Optional[pd.DataFrame] = None) -> "ContentBasedRecommender":
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.global_mean = float(train_df["rating"].mean()) if not train_df.empty else 3.5
        self.all_user_ids = set(train_df["user_id"].unique()) if not train_df.empty else set()

        # Build user ratings map
        self.user_ratings_map = {}
        if not train_df.empty:
            for uid, group in train_df.groupby("user_id"):
                self.user_ratings_map[int(uid)] = dict(zip(group["movie_id"].astype(int), group["rating"].astype(float)))
            self.movie_means = train_df.groupby("movie_id")["rating"].mean().to_dict()

        if movies_df is None:
            try:
                from src import db
                conn = db.get_connection()
                query = "SELECT movie_id, title, genres, release_year, overview, keywords, director, cast_members FROM movies;"
                movies_df = pd.read_sql_query(query, conn)
                conn.close()
            except Exception:
                movies_df = pd.DataFrame()

        if movies_df is None or movies_df.empty:
            unique_mids = train_df["movie_id"].unique() if not train_df.empty else []
            movies_df = pd.DataFrame({
                "movie_id": unique_mids,
                "title": [f"Movie {m}" for m in unique_mids],
                "genres": ["Drama"] * len(unique_mids),
                "release_year": [2000] * len(unique_mids),
                "overview": [""] * len(unique_mids),
                "keywords": [""] * len(unique_mids),
                "director": [""] * len(unique_mids),
                "cast_members": [""] * len(unique_mids)
            })

        self.all_movie_ids = set(movies_df["movie_id"].astype(int).tolist())
        self.movie_release_years = dict(zip(movies_df["movie_id"].astype(int), movies_df["release_year"].fillna(0).astype(int)))

        def build_soup(row):
            parts = [
                str(row.get("title", "") or ""),
                str(row.get("genres", "") or "").replace("|", " "),
                str(row.get("director", "") or ""),
                str(row.get("cast_members", "") or ""),
                str(row.get("keywords", "") or ""),
                str(row.get("overview", "") or "")
            ]
            return " ".join(p.strip() for p in parts if p.strip())

        soups = movies_df.apply(build_soup, axis=1).tolist()
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=self.max_features,
            min_df=1,
            token_pattern=r"(?u)\b\w+\b"
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(soups)
        
        m_ids = movies_df["movie_id"].astype(int).tolist()
        self.movie_id_to_idx = {mid: i for i, mid in enumerate(m_ids)}
        self.idx_to_movie_id = {i: mid for i, mid in enumerate(m_ids)}

        return self

    def predict(self, user_id: int, movie_id: int) -> float:
        if movie_id not in self.movie_id_to_idx:
            return float(self.movie_means.get(movie_id, self.global_mean))

        user_ratings = self.user_ratings_map.get(user_id, {})
        if not user_ratings:
            return float(np.clip(self.movie_means.get(movie_id, self.global_mean), 1.0, 5.0))

        rated_indices = []
        weights = []
        for mid, r in user_ratings.items():
            if mid in self.movie_id_to_idx:
                rated_indices.append(self.movie_id_to_idx[mid])
                weights.append(r - 2.5)

        if not rated_indices or sum(abs(w) for w in weights) == 0:
            return float(np.clip(self.movie_means.get(movie_id, self.global_mean), 1.0, 5.0))

        target_idx = self.movie_id_to_idx[movie_id]
        target_vec = self.tfidf_matrix[target_idx]

        sub_matrix = self.tfidf_matrix[rated_indices]
        weights_arr = np.array(weights).reshape(-1, 1)
        user_vec = np.asarray(sub_matrix.multiply(weights_arr).sum(axis=0)).ravel()
        norm = np.linalg.norm(user_vec)
        if norm > 0:
            user_vec = user_vec / norm

        dot_res = target_vec.dot(user_vec)
        sim = float(dot_res[0]) if hasattr(dot_res, "__getitem__") else float(dot_res)
        predicted = self.global_mean + sim * 2.0
        return float(np.clip(predicted, 1.0, 5.0))


class HybridRecommender(BaseRecommender):
    """
    Hybrid Recommender combining Collaborative Filtering (SVD / CF)
    and Content-Based Recommender.
    Formula:
        For movies with >= MIN_RATINGS_FOR_CF ratings:
            Score = alpha * CF_score + (1 - alpha) * Content_score
        For movies with < MIN_RATINGS_FOR_CF ratings (cold start / new releases):
            Score = Content_score
    Supports optional recent release boosting (2024-2026 films).
    """
    def __init__(
        self,
        cf_model: Optional[BaseRecommender] = None,
        content_model: Optional[ContentBasedRecommender] = None,
        alpha: float = config.HYBRID_ALPHA,
        min_ratings_for_cf: int = config.MIN_RATINGS_FOR_CF
    ):
        super().__init__(name="Hybrid (CF + Content)")
        self.cf_model = cf_model or SVDRecommender()
        self.content_model = content_model or ContentBasedRecommender()
        self.alpha = alpha
        self.min_ratings_for_cf = min_ratings_for_cf
        self.movie_rating_counts: Dict[int, int] = {}
        self.movie_release_years: Dict[int, int] = {}

    def fit(self, train_df: pd.DataFrame, movies_df: Optional[pd.DataFrame] = None) -> "HybridRecommender":
        self.global_mean = float(train_df["rating"].mean()) if not train_df.empty else 3.5
        self.all_user_ids = set(train_df["user_id"].unique()) if not train_df.empty else set()
        
        if not train_df.empty:
            self.movie_rating_counts = train_df.groupby("movie_id")["rating"].count().to_dict()
            for uid, group in train_df.groupby("user_id"):
                self.user_ratings_map[int(uid)] = dict(zip(group["movie_id"].astype(int), group["rating"].astype(float)))

        self.cf_model.fit(train_df)
        self.content_model.fit(train_df, movies_df=movies_df)

        self.all_movie_ids = self.cf_model.all_movie_ids.union(self.content_model.all_movie_ids)
        self.movie_release_years = self.content_model.movie_release_years
        return self

    def predict(self, user_id: int, movie_id: int) -> float:
        content_score = self.content_model.predict(user_id, movie_id)
        rating_count = self.movie_rating_counts.get(movie_id, 0)
        
        if rating_count >= self.min_ratings_for_cf:
            cf_score = self.cf_model.predict(user_id, movie_id)
            score = self.alpha * cf_score + (1.0 - self.alpha) * content_score
        else:
            score = content_score

        return float(np.clip(score, 1.0, 5.0))

    def recommend(
        self,
        user_id: int,
        n: int = config.DEFAULT_TOP_N,
        candidate_movie_ids: Optional[List[int]] = None,
        boost_recent: bool = False,
        boost_factor: float = 1.25,
        recent_year_threshold: int = 2024
    ) -> List[Tuple[int, float]]:
        user_rated = set(self.user_ratings_map.get(user_id, {}).keys())
        if candidate_movie_ids is not None:
            candidates = [m for m in candidate_movie_ids if m not in user_rated]
        else:
            candidates = [m for m in self.all_movie_ids if m not in user_rated]

        if not candidates:
            return []

        scores: List[Tuple[int, float]] = []
        for mid in candidates:
            score = self.predict(user_id, mid)
            if boost_recent:
                yr = self.movie_release_years.get(mid, 0)
                if yr >= recent_year_threshold:
                    score = min(5.0, score * boost_factor)
            scores.append((mid, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:n]


def train_and_save_all_models(
    train_df: Optional[pd.DataFrame] = None,
    save_dir: Optional[Path] = None
) -> Dict[str, BaseRecommender]:
    """
    Trains UserBasedCF, ItemBasedCF, SVDRecommender, ContentBasedRecommender, and HybridRecommender
    on train_df and saves them to models/ directory with joblib.
    """
    if train_df is None:
        train_path = config.PROCESSED_DATA_DIR / "train.csv"
        train_df = pd.read_csv(train_path)

    save_dir = save_dir or config.MODELS_DIR
    save_dir.mkdir(parents=True, exist_ok=True)

    print("[INFO] Training User-Based Collaborative Filtering...")
    ubcf = UserBasedCF().fit(train_df)
    ubcf.save(save_dir / "user_cf.joblib")

    print("[INFO] Training Item-Based Collaborative Filtering...")
    ibcf = ItemBasedCF().fit(train_df)
    ibcf.save(save_dir / "item_cf.joblib")

    print("[INFO] Training SVD Matrix Factorization...")
    svd = SVDRecommender().fit(train_df)
    svd.save(save_dir / "svd.joblib")

    print("[INFO] Training Content-Based Recommender...")
    content = ContentBasedRecommender().fit(train_df)
    content.save(save_dir / "content.joblib")

    print("[INFO] Training Hybrid Recommender...")
    hybrid = HybridRecommender(cf_model=svd, content_model=content).fit(train_df)
    hybrid.save(save_dir / "hybrid.joblib")

    print(f"[SUCCESS] All 5 models trained and saved to {save_dir}")
    return {"user_cf": ubcf, "item_cf": ibcf, "svd": svd, "content": content, "hybrid": hybrid}

if __name__ == "__main__":
    train_and_save_all_models()

