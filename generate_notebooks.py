"""
Generator script to build clean, reproducible Jupyter notebooks for the project.
"""

import json
from pathlib import Path

def create_notebook(cells):
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python",
                "version": "3.11"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 4
    }

def markdown_cell(source):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip().split("\n")]
    }

def code_cell(source):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.strip().split("\n")]
    }

def generate_notebooks(project_root: Path):
    nb_dir = project_root / "notebooks"
    nb_dir.mkdir(parents=True, exist_ok=True)

    # 1. 01_eda.ipynb
    eda_cells = [
        markdown_cell("""# 01. Exploratory Data Analysis (EDA) - MovieLens 100K 
This notebook explores the MovieLens 100K dataset, analyzing rating distributions, dataset sparsity, user engagement, movie popularity, and genre prevalence."""),
        code_cell("""import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Add project root to sys.path
PROJECT_ROOT = Path("..").resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config

sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams["figure.figsize"] = (10, 6)"""),
        markdown_cell("## 1. Load Cleaned Dataset"),
        code_cell("""movies_df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "movies_clean.csv")
ratings_df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "ratings_clean.csv")

print(f"Movies count: {len(movies_df)}")
print(f"Ratings count: {len(ratings_df)}")
print(f"Unique Users: {ratings_df['user_id'].nunique()}")
print(f"Unique Movies in ratings: {ratings_df['movie_id'].nunique()}")"""),
        markdown_cell("## 2. Rating Distribution"),
        code_cell("""plt.figure(figsize=(8, 5))
counts = ratings_df['rating'].value_counts().sort_index()
sns.barplot(x=counts.index, y=counts.values, palette="Blues_d")
plt.title("Distribution of Movie Ratings (1 - 5 Scale)", fontsize=14, fontweight="bold")
plt.xlabel("Rating", fontsize=12)
plt.ylabel("Number of Ratings", fontsize=12)
plt.show()

mean_rating = ratings_df['rating'].mean()
median_rating = ratings_df['rating'].median()
print(f"Global Mean Rating: {mean_rating:.2f}")
print(f"Global Median Rating: {median_rating:.2f}")"""),
        markdown_cell("## 3. Sparsity Analysis"),
        code_cell("""num_users = ratings_df['user_id'].nunique()
num_movies = ratings_df['movie_id'].nunique()
total_possible = num_users * num_movies
actual_ratings = len(ratings_df)
sparsity = (1.0 - (actual_ratings / total_possible)) * 100

print(f"Total possible entries: {total_possible:,}")
print(f"Observed ratings: {actual_ratings:,}")
print(f"Matrix Sparsity: {sparsity:.2f}%")"""),
        markdown_cell("## 4. User Activity and Movie Popularity"),
        code_cell("""fig, axes = plt.subplots(1, 2, figsize=(16, 5))

# Ratings per user
user_counts = ratings_df['user_id'].value_counts()
sns.histplot(user_counts, bins=40, kde=True, ax=axes[0], color="teal")
axes[0].set_title("Ratings Count per User (Long-Tail Distribution)", fontsize=13)
axes[0].set_xlabel("Number of Ratings given by User")
axes[0].set_ylabel("User Count")

# Ratings per movie
movie_counts = ratings_df['movie_id'].value_counts()
sns.histplot(movie_counts, bins=40, kde=True, ax=axes[1], color="coral")
axes[1].set_title("Ratings Count per Movie (Popularity Skew)", fontsize=13)
axes[1].set_xlabel("Number of Ratings received by Movie")
axes[1].set_ylabel("Movie Count")

plt.tight_layout()
plt.show()"""),
        markdown_cell("## 5. Top 15 Most Rated Movies"),
        code_cell("""top_movies = ratings_df['movie_id'].value_counts().head(15).reset_index()
top_movies.columns = ['movie_id', 'count']
top_movies = top_movies.merge(movies_df[['movie_id', 'title']], on='movie_id')

plt.figure(figsize=(10, 6))
sns.barplot(data=top_movies, y='title', x='count', palette='viridis')
plt.title("Top 15 Most Rated Movies in MovieLens 100K", fontsize=14, fontweight="bold")
plt.xlabel("Number of Ratings")
plt.ylabel("")
plt.show()"""),
        markdown_cell("## 6. Genre Breakdown"),
        code_cell("""all_genres = []
for genre_str in movies_df['genres'].dropna():
    all_genres.extend(genre_str.split('|'))

genre_series = pd.Series(all_genres).value_counts()
genre_series = genre_series[genre_series.index != 'Unknown']

plt.figure(figsize=(10, 6))
sns.barplot(y=genre_series.index, x=genre_series.values, palette='magma')
plt.title("Movie Count by Genre", fontsize=14, fontweight="bold")
plt.xlabel("Number of Titles")
plt.ylabel("")
plt.show()""")
    ]

    with open(nb_dir / "01_eda.ipynb", "w", encoding="utf-8") as f:
        json.dump(create_notebook(eda_cells), f, indent=2)

    # 2. 02_models.ipynb
    models_cells = [
        markdown_cell("""# 02. Collaborative Filtering Models & Similarity Analysis
This notebook inspects the trained User-Based CF, Item-Based CF, and SVD models, analyzes similarity structures, and demonstrates Top-N recommendations."""),
        code_cell("""import sys
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

PROJECT_ROOT = Path("..").resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config
from src.models import BaseRecommender, UserBasedCF, ItemBasedCF, SVDRecommender"""),
        markdown_cell("## 1. Load Trained Models and Metadata"),
        code_cell("""user_cf = BaseRecommender.load(PROJECT_ROOT / "models" / "user_cf.joblib")
item_cf = BaseRecommender.load(PROJECT_ROOT / "models" / "item_cf.joblib")
svd = BaseRecommender.load(PROJECT_ROOT / "models" / "svd.joblib")
movies_df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "movies_clean.csv").set_index("movie_id")

print(f"Loaded: {user_cf.name}, {item_cf.name}, {svd.name}")"""),
        markdown_cell("## 2. Item-Item Similarity Inspection\nLet's find the most similar movies to 'Toy Story (1995)' (movie_id = 1)."),
        code_cell("""target_mid = 1
toy_story_title = movies_df.loc[target_mid, 'title']
print(f"Finding movies most similar to: {toy_story_title}")

sim_series = item_cf.item_sim_df.loc[target_mid].sort_values(ascending=False).head(10)
sim_df = pd.DataFrame({'similarity': sim_series.values}, index=sim_series.index)
sim_df = sim_df.merge(movies_df[['title', 'genres']], left_index=True, right_index=True)
sim_df"""),
        markdown_cell("## 3. Compare Predictions for a Sample User & Unseen Movie"),
        code_cell("""sample_user = 1
sample_movie = 50  # Star Wars (1977)

pred_ub = user_cf.predict(sample_user, sample_movie)
pred_ib = item_cf.predict(sample_user, sample_movie)
pred_svd = svd.predict(sample_user, sample_movie)

print(f"Predicted ratings for User {sample_user} on Movie {sample_movie} ({movies_df.loc[sample_movie, 'title']}):")
print(f"  User-Based CF: {pred_ub:.2f}")
print(f"  Item-Based CF: {pred_ib:.2f}")
print(f"  SVD:           {pred_svd:.2f}")"""),
        markdown_cell("## 4. Generate Top-10 Recommendations & Verify Exclusion of Rated Movies"),
        code_cell("""top_recs = svd.recommend(user_id=sample_user, n=10)
rec_mids = [mid for mid, score in top_recs]
rec_scores = [score for mid, score in top_recs]

recs_table = pd.DataFrame({
    'movie_id': rec_mids,
    'predicted_rating': [round(s, 2) for s in rec_scores]
}).merge(movies_df[['title', 'genres', 'release_year']], on='movie_id')

user_rated = set(svd.user_ratings_map.get(sample_user, {}).keys())
overlap = set(rec_mids) & user_rated
assert len(overlap) == 0, "Error: Recommended movies contains already-rated movies!"
print(f"Verified: 0 already-rated movies in top-{len(top_recs)} recommendations!")
recs_table""")
    ]

    with open(nb_dir / "02_models.ipynb", "w", encoding="utf-8") as f:
        json.dump(create_notebook(models_cells), f, indent=2)

    # 3. 03_evaluation.ipynb
    eval_cells = [
        markdown_cell("""# 03. Model Evaluation & Benchmark Comparison
This notebook presents the benchmark results of User-Based CF, Item-Based CF, and SVD on the 80/20 test split, evaluating both rating prediction accuracy and Top-N ranking performance."""),
        code_cell("""import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

PROJECT_ROOT = Path("..").resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

results_csv = PROJECT_ROOT / "data" / "results.csv"
results_df = pd.read_csv(results_csv)
results_df"""),
        markdown_cell("## 1. Rating Prediction Error (RMSE & MAE)"),
        code_cell("""fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# RMSE
sns.barplot(data=results_df, x="Model", y="RMSE", palette="Blues_d", ax=axes[0])
axes[0].set_title("Root Mean Squared Error (RMSE) - Lower is Better", fontsize=13, fontweight="bold")
axes[0].set_ylabel("RMSE")
for p in axes[0].patches:
    axes[0].annotate(f"{p.get_height():.4f}", (p.get_x() + p.get_width() / 2., p.get_height() / 2),
                     ha='center', va='center', color='white', fontweight='bold')

# MAE
sns.barplot(data=results_df, x="Model", y="MAE", palette="Greens_d", ax=axes[1])
axes[1].set_title("Mean Absolute Error (MAE) - Lower is Better", fontsize=13, fontweight="bold")
axes[1].set_ylabel("MAE")
for p in axes[1].patches:
    axes[1].annotate(f"{p.get_height():.4f}", (p.get_x() + p.get_width() / 2., p.get_height() / 2),
                     ha='center', va='center', color='white', fontweight='bold')

plt.tight_layout()
plt.show()"""),
        markdown_cell("## 2. Top-N Ranking Performance (Precision@K and Recall@K)"),
        code_cell("""fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Precision@K
k_vals = [5, 10, 20]
for idx, row in results_df.iterrows():
    p_vals = [row[f"Precision@{k}"] for k in k_vals]
    axes[0].plot(k_vals, p_vals, marker='o', linewidth=2.5, label=row["Model"])

axes[0].set_title("Precision@K across K in {5, 10, 20}", fontsize=13, fontweight="bold")
axes[0].set_xlabel("K")
axes[0].set_ylabel("Precision")
axes[0].set_xticks(k_vals)
axes[0].legend()

# Recall@K
for idx, row in results_df.iterrows():
    r_vals = [row[f"Recall@{k}"] for k in k_vals]
    axes[1].plot(k_vals, r_vals, marker='s', linewidth=2.5, label=row["Model"])

axes[1].set_title("Recall@K across K in {5, 10, 20}", fontsize=13, fontweight="bold")
axes[1].set_xlabel("K")
axes[1].set_ylabel("Recall")
axes[1].set_xticks(k_vals)
axes[1].legend()

plt.tight_layout()
plt.show()"""),
        markdown_cell("## 3. Model Comparison Summary & Takeaways\n\n| Model | Primary Advantage | Primary Limitation | Ideal Production Use Case |\n|---|---|---|---|\n| **User-Based CF** | Intuitive serendipity; captures collective user taste | High compute cost $O(|U|^2)$; sparse neighbor overlap | Medium-sized user communities with high overlap |\n| **Item-Based CF** | Stable item similarity matrix; fast real-time serving | Requires sufficient ratings per item; popular item bias | E-commerce / catalogs where $|Items| \\ll |Users|$ |\n| **SVD Matrix Factorization** | Highest accuracy; robust to sparsity via latent space | Less explainable; requires periodic batch retraining | General personalized recommendation engines |")
    ]

    with open(nb_dir / "03_evaluation.ipynb", "w", encoding="utf-8") as f:
        json.dump(create_notebook(eval_cells), f, indent=2)

    print("[SUCCESS] All 3 Jupyter notebooks generated successfully.")

if __name__ == "__main__":
    generate_notebooks(Path(__file__).resolve().parent)
