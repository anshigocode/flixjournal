"""
Evaluation module (src/evaluate.py).
Computes offline rating prediction metrics (RMSE, MAE) and Top-N ranking metrics
(Precision@K, Recall@K for K in [5, 10, 20]) on the 80/20 test split.
Saves comparative evaluation results to data/results.csv.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error, mean_absolute_error

from src import config
from src.models import (
    BaseRecommender,
    UserBasedCF,
    ItemBasedCF,
    SVDRecommender,
    ContentBasedRecommender,
    HybridRecommender
)

def evaluate_rating_prediction(
    model: BaseRecommender,
    test_df: pd.DataFrame
) -> Tuple[float, float]:
    """
    Computes Root Mean Squared Error (RMSE) and Mean Absolute Error (MAE) on test_df.
    """
    actuals = test_df["rating"].values
    predictions = []
    
    for _, row in test_df.iterrows():
        pred = model.predict(int(row["user_id"]), int(row["movie_id"]))
        predictions.append(pred)
        
    predictions = np.array(predictions)
    rmse = float(np.sqrt(mean_squared_error(actuals, predictions)))
    mae = float(mean_absolute_error(actuals, predictions))
    return round(rmse, 4), round(mae, 4)

def evaluate_top_n(
    model: BaseRecommender,
    test_df: pd.DataFrame,
    k_list: List[int] = config.EVAL_K_LIST,
    threshold: float = config.RELEVANCE_THRESHOLD
) -> Dict[str, float]:
    """
    Computes Precision@K and Recall@K for K in k_list across all eligible test users.
    A movie is relevant if actual rating >= threshold (default 4.0).
    """
    user_groups = test_df.groupby("user_id")
    
    user_precision = {k: [] for k in k_list}
    user_recall = {k: [] for k in k_list}
    
    for uid, group in user_groups:
        relevant_movies = set(group[group["rating"] >= threshold]["movie_id"].tolist())
        if not relevant_movies:
            continue
            
        test_movie_ids = group["movie_id"].tolist()
        
        # Predict score for each candidate in test set
        movie_scores = []
        for mid in test_movie_ids:
            score = model.predict(int(uid), int(mid))
            movie_scores.append((mid, score))
            
        # Rank movies descending by predicted score
        movie_scores.sort(key=lambda x: x[1], reverse=True)
        ranked_movie_ids = [m for m, s in movie_scores]
        
        for k in k_list:
            top_k_recs = set(ranked_movie_ids[:k])
            hits = len(top_k_recs & relevant_movies)
            
            p_k = hits / float(k)
            r_k = hits / float(len(relevant_movies))
            
            user_precision[k].append(p_k)
            user_recall[k].append(r_k)
            
    metrics: Dict[str, float] = {}
    for k in k_list:
        mean_p = float(np.mean(user_precision[k])) if user_precision[k] else 0.0
        mean_r = float(np.mean(user_recall[k])) if user_recall[k] else 0.0
        metrics[f"Precision@{k}"] = round(mean_p, 4)
        metrics[f"Recall@{k}"] = round(mean_r, 4)
        
    return metrics

def run_evaluation_pipeline(
    train_df: Optional[pd.DataFrame] = None,
    test_df: Optional[pd.DataFrame] = None,
    models_dict: Optional[Dict[str, BaseRecommender]] = None,
    save_path: Optional[Path | str] = None
) -> pd.DataFrame:
    """
    Evaluates User-Based CF, Item-Based CF, and SVD on the test set.
    Outputs comparison DataFrame and saves to data/results.csv.
    """
    if train_df is None:
        train_df = pd.read_csv(config.PROCESSED_DATA_DIR / "train.csv")
    if test_df is None:
        test_df = pd.read_csv(config.PROCESSED_DATA_DIR / "test.csv")
        
    save_path = Path(save_path or config.RESULTS_PATH)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Load or fit models
    if models_dict is None:
        models_dict = {}
        model_configs = [
            ("User-Based CF", "user_cf.joblib", UserBasedCF),
            ("Item-Based CF", "item_cf.joblib", ItemBasedCF),
            ("SVD", "svd.joblib", SVDRecommender),
            ("Content-Based", "content.joblib", ContentBasedRecommender),
            ("Hybrid (CF + Content)", "hybrid.joblib", HybridRecommender),
        ]
        for key, fname, cls in model_configs:
            m_path = config.MODELS_DIR / fname
            if m_path.exists():
                print(f"[INFO] Loading {key} from {m_path}...")
                models_dict[key] = BaseRecommender.load(m_path)
            else:
                print(f"[INFO] Training {key} on train set...")
                models_dict[key] = cls().fit(train_df)
                    
    results_list = []
    print("\n" + "=" * 60)
    print("           MODEL EVALUATION BENCHMARK")
    print("=" * 60)
    
    for model_name, model in models_dict.items():
        print(f"\n[INFO] Evaluating {model_name}...")
        rmse, mae = evaluate_rating_prediction(model, test_df)
        print(f"  -> Rating Prediction: RMSE = {rmse:.4f}, MAE = {mae:.4f}")
        
        top_n_metrics = evaluate_top_n(model, test_df, k_list=config.EVAL_K_LIST, threshold=config.RELEVANCE_THRESHOLD)
        print(f"  -> Top-N Ranking: {top_n_metrics}")
        
        row = {
            "Model": model_name,
            "RMSE": rmse,
            "MAE": mae,
            **top_n_metrics
        }
        results_list.append(row)
        
    results_df = pd.DataFrame(results_list)
    results_df.to_csv(save_path, index=False)
    print("\n" + "=" * 60)
    print(f"[SUCCESS] Evaluation complete. Results saved to {save_path}:")
    print(results_df.to_string(index=False))
    print("=" * 60 + "\n")
    return results_df

if __name__ == "__main__":
    run_evaluation_pipeline()
