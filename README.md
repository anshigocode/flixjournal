# 🎬 FlixJournal

---

## 🛠️ Tech Stack

- **Language**: Python 3.11
- **Web App**: Streamlit (`app/`)
- **Recommenders**: Scikit-learn, Scikit-surprise (with `TruncatedSVD` fallback), SciPy, NumPy, Pandas, Joblib
- **Database**: SQLite3 with FTS5 full-text search triggers and indexes (`data/app.db`)
- **Auth & Security**: `bcrypt` password hashing, parameterized SQL queries
- **Charts**: Plotly (`plotly.graph_objects`)
- **Testing**: `pytest`

---

## 🖥️ Pages

- **`app/main.py` — Home / Mission Control**: Sign In, Create Account, 5-film onboarding wizard, user taste KPIs, and Quick Jump navigation.
- **`app/pages/1_Browse.py` — Browse Catalogue**: Search by title, filter by genre and release year, sort (`Most Rated`, `Top Rated`, `Newest`, `Oldest`, `A–Z`), paginate (24 titles/page), and rate inline.
- **`app/pages/2_My_Ratings.py` — Film Diary**: Personal stats (`Films Rated`, `Avg Rating`, `Loved >= 4★`, `Top Genre`), diary search/genre/minimum-score filters, and rating edit/remove controls.
- **`app/pages/3_Recommendations.py` — Tonight's Picks**: Segmented engine selector (`Hybrid (CF + Content)`, `SVD`, `Item-Based CF`, `User-Based CF`), Top-N slider (5–30), genre filter, `Boost 2024–2026 releases` toggle, and Bayesian weighted popular-picks fallback for cold-start users (`< 5` ratings).
- **`app/pages/4_Model_Comparison.py` — Model Benchmarks**: KPI tiles and Plotly charts comparing RMSE, MAE, Precision@K, and Recall@K from `data/results.csv`.

---

## 📁 Project Structure

```text
flixjournal/
├── app/
│   ├── main.py
│   ├── components.py
│   ├── styles.py
│   ├── utils.py
│   ├── pages/
│   │   ├── 1_Browse.py
│   │   ├── 2_My_Ratings.py
│   │   ├── 3_Recommendations.py
│   │   └── 4_Model_Comparison.py
│   └── static/posters/
├── src/
│   ├── config.py
│   ├── auth.py
│   ├── db.py
│   ├── data_prep.py
│   ├── models.py
│   ├── recommender.py
│   └── evaluate.py
├── scripts/
│   ├── migrate_schema.py
│   ├── ingest_tmdb.py
│   └── import_movielens.py
├── tests/
│   ├── test_data_prep.py
│   ├── test_db.py
│   ├── test_hybrid.py
│   ├── test_models.py
│   ├── test_recommender.py
│   └── test_reviews.py
├── notebooks/
│   ├── 01_eda.ipynb
│   ├── 02_models.ipynb
│   └── 03_evaluation.ipynb
├── data/
│   └── results.csv
├── .streamlit/config.toml
├── .env.example
├── .gitignore
├── download_data.py
├── generate_notebooks.py
└── requirements.txt
```

---

## 🚀 Setup & Installation

```bash
git clone https://github.com/anshigocode/flixjournal.git
cd flixjournal
python -m venv venv
.\venv\Scripts\activate      # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
pip install plotly           # Required for charts in Model Benchmarks
```

### TMDB API Key Configuration

1. Create a free account at [themoviedb.org](https://www.themoviedb.org/signup) and generate an API Key (v3) or Read Access Token (v4) in **Settings → API**.
2. Copy `.env.example` to `.env`:

```env
TMDB_API_KEY=your_tmdb_api_key_or_token_here
```

Never commit `.env` (already listed in `.gitignore`).

---

## 🗄️ Data Pipeline & TMDB Ingestion

### 1. Migrate SQLite Schema

```bash
python scripts/migrate_schema.py
```

Non-destructively adds TMDB metadata columns, `reviews` and `review_likes` tables, performance indexes (`release_year`, `popularity`, `genres`, unique `tmdb_id`), and the `movies_fts` FTS5 virtual table while preserving existing users and ratings.

### 2. Ingest TMDB Catalogue

```bash
# Quick sample (top movies from 2025)
python scripts/ingest_tmdb.py --sample

# Specific year
python scripts/ingest_tmdb.py --year 2025

# Full configured range (resumable via data/tmdb_checkpoint.json)
python scripts/ingest_tmdb.py

# Incremental updates (new releases since YYYY-MM-DD)
python scripts/ingest_tmdb.py --since 2026-01-01

# Refresh cached records older than 5 months
python scripts/ingest_tmdb.py --refresh
```

> **Catalogue Thresholds (`src/config.py`)**: TMDB indexes hundreds of thousands of obscure titles, so "all movies" in FlixJournal refers to films meeting the quality filters `TMDB_MIN_VOTE_COUNT = 50`, `MIN_YEAR = 1900`, and `MAX_YEAR = 2026` (capped at `~25 req/sec`). Lowering `TMDB_MIN_VOTE_COUNT` or broadening the year bounds increases both catalogue size and ingestion time. Movie posters (`w342`) and backdrops (`w1280`) are loaded directly from TMDB's image CDN (`https://image.tmdb.org/t/p/...`) and never re-hosted locally.

### 3. Import & Link MovieLens Ratings

```bash
python scripts/import_movielens.py
```

Downloads `ml-latest-small` if missing, maps MovieLens `movieId` rows onto `tmdb_id` via `links.csv`, skips unmapped rows, and preserves all existing in-app user accounts and ratings.

---

## 🧠 Models & Evaluation

### Train All Models

```bash
python -m src.models
```

Trains and saves five serialized artifacts to `models/`:
- `user_cf.joblib` (`UserBasedCF`)
- `item_cf.joblib` (`ItemBasedCF`)
- `svd.joblib` (`SVDRecommender`)
- `content.joblib` (`ContentBasedRecommender` — TF-IDF over title, genres, director, cast, keywords, and overview)
- `hybrid.joblib` (`HybridRecommender` — `alpha * CF + (1 - alpha) * Content` with `HYBRID_ALPHA = 0.65` for movies with `>= 5` ratings, falling back to pure content similarity for cold-start/recent releases)

### Offline Evaluation

```bash
python -m src.evaluate
```

Evaluation in `data/results.csv` runs on the held-out 20% test split across **movies that have ratings** (`RELEVANCE_THRESHOLD = 4.0`):

| Model | RMSE | MAE | Precision@5 | Recall@5 | Precision@10 | Recall@10 | Precision@20 | Recall@20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **User-Based CF** | 0.9278 | 0.7253 | 0.7190 | 0.5316 | 0.5964 | 0.7324 | 0.4369 | 0.8883 |
| **SVD** | 0.9335 | 0.7361 | 0.7045 | 0.5227 | 0.5869 | 0.7265 | 0.4342 | 0.8863 |
| **Hybrid (CF + Content)** | 0.9609 | 0.7631 | 0.7085 | 0.5213 | 0.5888 | 0.7282 | 0.4346 | 0.8862 |
| **Item-Based CF** | 0.9816 | 0.7713 | 0.7016 | 0.5185 | 0.5876 | 0.7268 | 0.4355 | 0.8870 |
| **Content-Based** | 1.1518 | 0.9089 | 0.5794 | 0.4592 | 0.4941 | 0.6645 | 0.3835 | 0.8398 |

---

## 💬 Reviews Backend (`src/db.py`)

- **Schema**: `reviews` (`review_id`, `user_id`, `movie_id`, `rating`, `title`, `body`, `contains_spoilers`, `watched_on`, `created_at`, `updated_at`, `UNIQUE(user_id, movie_id)`) and `review_likes` (`user_id`, `review_id` composite PK).
- **Validation & Sync**: Accepts ratings from `0.5` to `5.0`, optional title up to 80 chars, and review body from 10 to 2000 chars. `add_or_update_review()` automatically upserts the rating into `ratings` so recommendations reflect new reviews immediately.
- **Helpful Likes**: `toggle_review_like()` blocks authors from liking their own reviews.

---

## ▶️ Run App & Tests

Start the Streamlit web app:

```bash
streamlit run app/main.py
```

Open `http://localhost:8501` in your browser.

Run the full unit test suite (31 tests across 6 modules):

```bash
pytest
```

---

## ⚖️ TMDB Attribution

This product uses the TMDB API but is not endorsed or certified by TMDB.
