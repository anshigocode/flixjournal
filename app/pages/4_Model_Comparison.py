"""
Model Comparison page (app/pages/4_Model_Comparison.py).
Visualizes offline evaluation results comparing User-Based CF, Item-Based CF, and SVD
across RMSE, MAE, Precision@K, and Recall@K.
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd
import altair as alt

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config
from app.utils import init_session, render_sidebar, get_evaluation_results

st.set_page_config(page_title="Model Comparison", page_icon="📊", layout="wide")
init_session()
render_sidebar()

st.title("📊 Collaborative Filtering Model Comparison")
st.caption("Benchmark comparison of User-Based CF, Item-Based CF, and SVD on the 80/20 test split.")

results_df = get_evaluation_results()

if results_df is None or results_df.empty:
    st.error("No evaluation results found in `data/results.csv`. Please run `python -m src.evaluate` to generate benchmark metrics.")
else:
    # Summary KPI Cards
    best_rmse_row = results_df.loc[results_df["RMSE"].idxmin()]
    best_p10_row = results_df.loc[results_df["Precision@10"].idxmax()]
    best_r10_row = results_df.loc[results_df["Recall@10"].idxmax()]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(
            label="Lowest Prediction Error (RMSE)",
            value=f"{best_rmse_row['RMSE']:.4f}",
            delta=f"Best: {best_rmse_row['Model']}",
            delta_color="inverse"
        )
    with col2:
        st.metric(
            label="Highest Precision@10",
            value=f"{best_p10_row['Precision@10']:.4f}",
            delta=f"Best: {best_p10_row['Model']}"
        )
    with col3:
        st.metric(
            label="Highest Recall@10",
            value=f"{best_r10_row['Recall@10']:.4f}",
            delta=f"Best: {best_r10_row['Model']}"
        )

    st.markdown("---")

    # Metrics Table
    st.subheader("📋 Evaluation Benchmark Summary")
    st.dataframe(
        results_df.style.format({
            "RMSE": "{:.4f}",
            "MAE": "{:.4f}",
            "Precision@5": "{:.4f}",
            "Recall@5": "{:.4f}",
            "Precision@10": "{:.4f}",
            "Recall@10": "{:.4f}",
            "Precision@20": "{:.4f}",
            "Recall@20": "{:.4f}",
        }),
        use_container_width=True
    )

    st.markdown("---")
    
    # Visualizations
    st.subheader("📈 Visual Performance Comparison")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("#### 1. Rating Prediction Error (Lower is Better)")
        error_df = pd.melt(results_df, id_vars=["Model"], value_vars=["RMSE", "MAE"], var_name="Metric", value_name="Error")
        
        error_chart = alt.Chart(error_df).mark_bar().encode(
            x=alt.X("Model:N", title="Algorithm"),
            y=alt.Y("Error:Q", title="Error Score"),
            color=alt.Color("Metric:N", scale=alt.Scale(range=["#3b82f6", "#10b981"])),
            xOffset="Metric:N",
            tooltip=["Model", "Metric", "Error"]
        ).properties(height=320)
        st.altair_chart(error_chart, use_container_width=True)

    with chart_col2:
        st.markdown("#### 2. Top-N Ranking Precision@K")
        p_df = pd.melt(
            results_df,
            id_vars=["Model"],
            value_vars=["Precision@5", "Precision@10", "Precision@20"],
            var_name="K",
            value_name="Precision"
        )
        p_df["K_int"] = p_df["K"].apply(lambda x: int(x.split("@")[1]))

        p_chart = alt.Chart(p_df).mark_line(point=True).encode(
            x=alt.X("K_int:O", title="K (List Size)"),
            y=alt.Y("Precision:Q", title="Precision@K"),
            color=alt.Color("Model:N", scale=alt.Scale(scheme="category10")),
            tooltip=["Model", "K", "Precision"]
        ).properties(height=320)
        st.altair_chart(p_chart, use_container_width=True)

    # Recall chart
    st.markdown("#### 3. Top-N Ranking Recall@K")
    r_df = pd.melt(
        results_df,
        id_vars=["Model"],
        value_vars=["Recall@5", "Recall@10", "Recall@20"],
        var_name="K",
        value_name="Recall"
    )
    r_df["K_int"] = r_df["K"].apply(lambda x: int(x.split("@")[1]))

    r_chart = alt.Chart(r_df).mark_line(point=True).encode(
        x=alt.X("K_int:O", title="K (List Size)"),
        y=alt.Y("Recall:Q", title="Recall@K"),
        color=alt.Color("Model:N", scale=alt.Scale(scheme="category10")),
        tooltip=["Model", "K", "Recall"]
    ).properties(height=280)
    st.altair_chart(r_chart, use_container_width=True)

    st.markdown("---")

    # Architectural Trade-offs
    st.subheader("💡 Architectural Trade-offs & Analysis")
    st.markdown("""
    | Approach | Underlying Mechanism | Primary Strengths | Primary Weaknesses | Production Suitability |
    | :--- | :--- | :--- | :--- | :--- |
    | **User-Based CF** | Pearson correlation / Cosine on mean-centered user rating vectors; top-$k$ nearest neighbors. | Simple, intuitive, discovers serendipitous matches across diverse categories. | Scalability bottleneck $O(|U|^2)$ as user base grows; sensitive to sparse overlap. | Moderate-scale user communities with active engagement. |
    | **Item-Based CF** | Cosine similarity between item vectors across all users. | Stable item similarity matrix; fast real-time inference (no user-user search). | Requires sufficient ratings per item; tends to favor popular items. | Large-scale e-commerce / catalogs where $|Items| \\ll |Users|$. |
    | **SVD Matrix Factorization** | Low-rank matrix decomposition capturing latent taste factors (regularized SGD). | Handles matrix sparsity effectively; strong generalization and fast $O(k)$ inference. | Latent factors are hard to explain to end-users; requires batch retraining. | Modern recommendation backends with millions of ratings. |
    """)
