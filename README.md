# 🎬 Movie Recommendation System (MovieRecSys)

A complete, production-grade personalized movie recommendation platform built with collaborative filtering algorithms on the **MovieLens 100K** dataset, persisted in **SQLite**, and delivered via an interactive multi-page **Streamlit** web application.

---

## 📌 Architecture & Design

```mermaid
flowchart TD
    subgraph Data Pipeline
        ML[MovieLens 100K] --> DP[data_prep.py]
        DP --> SQLite[(SQLite app.db)]
        DP --> Split[Train/Test 80/20]
    end

    subgraph Collaborative Filtering Models
        Split --> UBCF[User-Based CF Cosine / Pearson]
        Split --> IBCF[Item-Based CF Cosine]
        Split --> SVD[SVD Matrix Factorization]
        UBCF --> Models[(models/*.joblib)]
        IBCF --> Models
        SVD --> Models
    end

    subgraph Service Layer
        Models --> RecService[RecommenderService]
        SQLite --> RecService
        RecService --> Fallback[Bayesian Weighted Fallback for Cold Start]
    end

    subgraph Streamlit Web Application
        RecService --> App[Streamlit App]
        App --> P1[Home & Onboarding Wizard]
        App --> P2[Browse & Search Catalog]
        App --> P3[My Ratings History & Edit/Delete]
        App --> P4[Top-N Recommendations & Live Rating]
        App --> P5[Model Comparison Dashboard]
    end
```

---

## 🛠️ Tech Stack

- **Python**: 3.11
- **Data & Linear Algebra**: Pandas, NumPy, Scikit-learn, Scikit-surprise (with automatic TruncatedSVD fallback)
- **Database**: SQLite3 with indexes and unique constraint on `(user_id, movie_id)`
- **Security & Auth**: bcrypt password hashing
- **UI Framework**: Streamlit with `@st.cache_resource` and `@st.cache_data`
- **Model Serialization**: joblib
- **Testing**: pytest (22 passing unit tests)
- **Interactive Notebooks**: Jupyter Notebook

---

## 📂 Project Structure

```
movie-recsys/
├── app/
│   ├── main.py                  # Entrypoint, Auth & New User Onboarding
│   ├── utils.py                 # Shared caching, session helpers, sidebar
│   └── pages/
│       ├── 1_Browse.py          # Search catalog, genre/year filters, 1-5 rating
│       ├── 2_My_Ratings.py      # Rating history with inline edit and delete
│       ├── 3_Recommendations.py # Top-N recommendation engine with rate-in-place
│       └── 4_Model_Comparison.py# Interactive benchmark metrics and charts
├── data/
│   ├── ml-100k/                 # Raw MovieLens 100K files (u.data, u.item, etc.)
│   ├── processed/               # Cleaned datasets, 80/20 train/test splits
│   ├── app.db                   # SQLite database (seeded with 97K+ ratings)
│   └── results.csv              # Offline evaluation metrics
├── models/
│   ├── user_cf.joblib           # Precomputed User-Based CF model
│   ├── item_cf.joblib           # Precomputed Item-Based CF model
│   └── svd.joblib               # Precomputed SVD model
├── notebooks/
│   ├── 01_eda.ipynb             # Exploratory Data Analysis & sparsity
│   ├── 02_models.ipynb          # Model similarity inspection & predictions
│   └── 03_evaluation.ipynb      # Metrics calculation & comparison charts
├── src/
│   ├── __init__.py
│   ├── config.py                # Centralized hyperparameters & paths
│   ├── data_prep.py             # Data loader, cleaner, year/genre extraction, splits
│   ├── db.py                    # SQLite schema, queries, user & rating CRUD
│   ├── auth.py                  # Bcrypt password hashing & validation
│   ├── models.py                # BaseRecommender, UserBasedCF, ItemBasedCF, SVDRecommender
│   ├── recommender.py           # Top-N recommendation service & Bayesian cold start
│   └── evaluate.py              # RMSE, MAE, Precision@K, Recall@K benchmark
├── tests/
│   ├── test_data_prep.py        # Data pipeline tests
│   ├── test_db.py               # Database and authentication tests
│   ├── test_models.py           # Model fitting, prediction, and persistence tests
│   └── test_recommender.py      # Recommendation and cold-start fallback tests
├── download_data.py             # Automated dataset downloader
├── requirements.txt             # Pinned Python package dependencies
├── .gitignore                   # Ignored files (venv, caches, temporary files)
└── README.md
```

---

## ⚡ Quick Start

### 1. Clone & Set Up Environment
```bash
# Clone or navigate to the project directory
cd movie-recsys

# Create a Python 3.11 virtual environment
py -3.11 -m venv venv

# Activate virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux/macOS:
source venv/bin/activate

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Download Data & Prepare Files
```bash
# 1. Download and extract MovieLens 100K
python download_data.py

# 2. Clean data, extract features, filter sparsity, and produce 80/20 train/test split
python -m src.data_prep
```

### 3. Initialize & Seed SQLite Database
```bash
# Creates users, movies, ratings tables, indexes, and seeds 1,682 movies & 97K+ ratings
python -m src.db
```

### 4. Train Models & Run Evaluation Benchmark
```bash
# Train and serialize all 3 models to models/
python -m src.models

# Run evaluation benchmark on the 80/20 test split (saves data/results.csv)
python -m src.evaluate
```

### 5. Launch the Streamlit Web Application
```bash
streamlit run app/main.py
```
Open your browser at `http://localhost:8501`.

---

## 📊 Offline Evaluation Benchmark Results

Evaluated on the held-out 20% test split (19,548 ratings across 932 users) with relevance threshold $r \ge 4.0$:

| Model | Rating RMSE ↓ | Rating MAE ↓ | Precision@5 ↑ | Recall@5 ↑ | Precision@10 ↑ | Recall@10 ↑ | Precision@20 ↑ | Recall@20 ↑ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **User-Based CF** | **0.9278** | **0.7253** | **0.7190** | **0.5316** | **0.5964** | **0.7324** | **0.4369** | **0.8883** |
| **SVD Matrix Factorization** | 0.9335 | 0.7361 | 0.7045 | 0.5227 | 0.5869 | 0.7265 | 0.4342 | 0.8863 |
| **Item-Based CF** | 0.9816 | 0.7713 | 0.7016 | 0.5185 | 0.5876 | 0.7268 | 0.4355 | 0.8870 |

### Model Analysis & Trade-offs
1. **User-Based CF**:
   - Best overall RMSE (0.9278) and highest Precision@5 (71.9%) on MovieLens 100K due to high user overlap.
   - *Limitation*: Higher computational complexity $O(|U|^2)$ that does not scale well to millions of users without approximate nearest neighbor indexing.
2. **SVD Matrix Factorization**:
   - Near-optimal RMSE (0.9335) with extremely fast $O(k)$ inference latency (< 5 ms per query).
   - Handles matrix sparsity exceptionally well through low-rank latent factor representation.
3. **Item-Based CF**:
   - Highly stable item-item similarity matrix that can be precomputed and cached offline.
   - Ideal for large-scale production catalogs where the number of items is much smaller than the number of users.

---

## 🌟 Key Features & User Experience

### 1. New User Onboarding & Cold Start Fallback
- New users with $< 5$ ratings are automatically guided through an onboarding flow to rate 5–10 diverse, popular movies.
- If a user has $< 5$ ratings, the system provides a robust **Bayesian Weighted Rating (IMDb formula)** fallback:
  $$WR = \left(\frac{v}{v+m}\right) R + \left(\frac{m}{v+m}\right) C$$
  guaranteeing that new users always receive quality recommendations without crashes.

### 2. Catalog Browser
- Live search by movie title, genre multi-select, and release year range slider.
- Real-time rating widget allowing users to rate movies (1.0 to 5.0 stars) with immediate SQLite persistence.

### 3. My Ratings Management
- Complete rating history with statistics and a distribution bar chart.
- Inline rating update (edit) and delete capabilities.

### 4. Interactive Recommendation Hub
- Switch between **SVD**, **Item-Based CF**, and **User-Based CF** on the fly.
- Configurable Top-N slider (5 to 30) and optional genre filtering.
- Guaranteed exclusion: **movies already rated by the user are never recommended**.
- One-click rate-in-place widget right on recommendation cards.

### 5. Instant Demo Login
- Convenient login selector with pre-seeded MovieLens users (e.g. `user_1` to `user_943`, password: `movielens`) for instant demonstration.

---

## 🧪 Running Unit Tests

Run the full pytest suite:
```bash
pytest -v tests/
```
Output:
```
tests/test_data_prep.py ........                                         [ 36%]
tests/test_db.py ....                                                    [ 54%]
tests/test_models.py .....                                               [ 77%]
tests/test_recommender.py .....                                          [100%]

============================= 22 passed in 4.51s ==============================
```

---

## 📓 Running Jupyter Notebooks

Launch Jupyter to explore the analyses:
```bash
jupyter notebook
```
- Open `notebooks/01_eda.ipynb` for dataset exploration and sparsity visualizations.
- Open `notebooks/02_models.ipynb` for similarity matrix inspection.
- Open `notebooks/03_evaluation.ipynb` for evaluation benchmarking and charts.
