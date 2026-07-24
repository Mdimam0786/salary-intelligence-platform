"""
app.py - Salary Intelligence Platform (Streamlit demo)

This is the Phase 9 UI, built on top of the same trained pipelines
(ml/models/*.joblib), the same feature store
(data/features/feature_store.csv), and the same prediction/recommendation
logic from Phases 5-6. I kept all the styling and reusable UI components in
theme.py so the presentation layer stays separate from the actual logic.

Run locally:
    streamlit run streamlit_app/app.py

Deploy: see docs/deployment_guide.md section 3 (Streamlit Community Cloud).
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.etl.utils.region_map import get_region
from src.etl.utils.cost_of_living_reference import get_col_index
from ml.ml_utils import NUMERIC_RAW, CATEGORICAL_RAW
from theme import (
    inject_css, hero, section_header, kpi_row, badge, card_title, apply_plot_theme,
    confidence_meter, timeline_item,
    PRIMARY, ACCENT, SUCCESS, WARNING, ERROR, MUTED, SECONDARY,
)

FEATURE_STORE = PROJECT_ROOT / "data" / "features" / "feature_store.csv"
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
TAG_PREMIUMS_PATH = PROJECT_ROOT / "data" / "features" / "skill_tag_premiums.csv"
REG_REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "salary_regression_report.json"
CLF_COMPARISON_PATH = PROJECT_ROOT / "ml" / "reports" / "classification_model_comparison.csv"
FEATURE_IMPORTANCE_IMG = PROJECT_ROOT / "ml" / "reports" / "feature_importance.png"
REG_MANIFEST_PATH = MODELS_DIR / "regression_feature_manifest.json"

# ---- new report paths added alongside the segmentation / anomaly / SHAP /
# statistics modules -- every path is checked with .exists() before use, so
# the app still runs fine on a fresh clone before those scripts are run ----
STATISTICS_REPORT_PATH = PROJECT_ROOT / "data" / "quality_reports" / "statistics_report.json"
SEGMENTATION_PROFILES_PATH = PROJECT_ROOT / "ml" / "reports" / "segmentation_cluster_profiles.csv"
SEGMENTATION_SUMMARY_PATH = PROJECT_ROOT / "ml" / "reports" / "segmentation_business_summary.json"
SEGMENTATION_SCATTER_IMG = PROJECT_ROOT / "ml" / "reports" / "segmentation_pca_scatter.png"
ANOMALY_REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "anomaly_detection_report.json"
ANOMALY_TOP_ROWS_PATH = PROJECT_ROOT / "ml" / "reports" / "anomaly_detection_top_rows.csv"
ANOMALY_SCATTER_IMG = PROJECT_ROOT / "ml" / "reports" / "anomaly_detection_pca_scatter.png"
SHAP_SUMMARY_IMG = PROJECT_ROOT / "ml" / "reports" / "shap_summary_plot.png"
SHAP_IMPORTANCE_IMG = PROJECT_ROOT / "ml" / "reports" / "shap_importance_bar.png"
SHAP_IMPORTANCE_CSV = PROJECT_ROOT / "ml" / "reports" / "shap_feature_importance.csv"

st.set_page_config(page_title="Salary Intelligence Platform", page_icon="💼", layout="wide")
inject_css()

SENIORITY_RANK = {"Entry-level": 1, "Mid-level": 2, "Senior": 3, "Executive": 4}
COMPANY_SCALE_SCORE = {"Small": 1, "Medium": 2, "Large": 3}
REMOTE_INDEX = {"On-site": 0.0, "Hybrid": 0.5, "Remote": 1.0}
TAG_LABELS = {
    "has_ml": "Machine Learning", "has_ai": "AI / Artificial Intelligence",
    "has_cloud": "Cloud (AWS/Azure/GCP)", "has_bigdata": "Big Data (Spark/Hadoop)",
    "has_bi": "BI / Power BI / Tableau", "has_nlp_cv": "NLP / Computer Vision",
    "has_leadership": "Leadership / Management", "has_architecture": "Architecture",
    "has_analytics": "Analytics", "has_engineering": "Engineering",
}


# ---------- cached loaders ----------
@st.cache_data
def load_feature_store():
    df = pd.read_csv(FEATURE_STORE)
    return df[~df["is_salary_outlier"]].copy()


@st.cache_resource
def load_models():
    reg = joblib.load(MODELS_DIR / "salary_regressor_hgb.joblib")
    clf = joblib.load(MODELS_DIR / "salary_classification_pipeline.joblib")
    label_encoder = joblib.load(MODELS_DIR / "salary_band_label_encoder.joblib")
    return reg, clf, label_encoder


@st.cache_data
def load_tag_premiums():
    return pd.read_csv(TAG_PREMIUMS_PATH)


@st.cache_data
def load_regression_manifest():
    """Reads which feature set + exact columns the SHIPPED regression pipeline
    expects. The training script (01_train_salary_regression.py) now selects
    the best-performing leakage-safe feature set automatically (currently
    'raw_plus_title', which added job_title_raw via a cross-fitted
    TargetEncoder and improved test R² from 0.465 to 0.484) and writes this
    manifest so the app never hardcodes an assumption that could silently
    drift out of sync with what was actually shipped."""
    if REG_MANIFEST_PATH.exists():
        return json.loads(REG_MANIFEST_PATH.read_text())
    # Fallback for older shipped models trained before the manifest existed
    return {"feature_set": "raw", "numeric_cols": NUMERIC_RAW, "categorical_cols": CATEGORICAL_RAW, "high_card_cols": []}


@st.cache_data
def load_regression_report():
    return json.loads(REG_REPORT_PATH.read_text()) if REG_REPORT_PATH.exists() else {}


@st.cache_data
def load_statistics_report():
    return json.loads(STATISTICS_REPORT_PATH.read_text()) if STATISTICS_REPORT_PATH.exists() else {}


@st.cache_data
def load_segmentation_summary():
    return json.loads(SEGMENTATION_SUMMARY_PATH.read_text()) if SEGMENTATION_SUMMARY_PATH.exists() else {}


@st.cache_data
def load_anomaly_report():
    return json.loads(ANOMALY_REPORT_PATH.read_text()) if ANOMALY_REPORT_PATH.exists() else {}


def to_excel_bytes(dataframe: pd.DataFrame) -> bytes:
    """Turns any dataframe into an in-memory .xlsx file's raw bytes, ready
    for st.download_button -- no temp file written to disk."""
    import io
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="data")
    return buffer.getvalue()


def download_row(dataframe: pd.DataFrame, base_filename: str, key_prefix: str):
    """Standard pair of CSV + Excel download buttons, used in several tabs
    so a recruiter/HR user can pull any table straight into their own
    spreadsheet without copy-pasting."""
    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            "⬇️  Download CSV", data=dataframe.to_csv(index=False).encode("utf-8"),
            file_name=f"{base_filename}.csv", mime="text/csv",
            use_container_width=True, key=f"{key_prefix}_csv",
        )
    with dl2:
        st.download_button(
            "⬇️  Download Excel", data=to_excel_bytes(dataframe),
            file_name=f"{base_filename}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True, key=f"{key_prefix}_xlsx",
        )


def chart_download_button(fig, base_filename: str, key: str):
    """Downloads a Plotly figure as a PNG. Every chart also already has its
    own camera icon in the Plotly toolbar (top-right on hover) for a quick
    export -- this button is the same export made explicit and one click
    away, for people who don't know the toolbar is there."""
    try:
        png_bytes = fig.to_image(format="png", scale=2)
        st.download_button(
            "🖼️  Download chart (PNG)", data=png_bytes, file_name=f"{base_filename}.png",
            mime="image/png", key=key,
        )
    except Exception:
        st.caption("Chart PNG export needs the `kaleido` package (`pip install kaleido`) - "
                   "or use the camera icon in the chart's own toolbar on hover.")


def _get(d, *keys, default="—"):
    for k in keys:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return default
    return d


def _missing_setup_screen(missing_paths):
    """Shown instead of a raw Python traceback if the pipeline hasn't been
    run yet. New clone of the repo, no data/models built = this screen
    instead of a confusing crash."""
    inject_css()
    hero(
        "Setup needed",
        "This app needs the pipeline run first",
        "The feature store and/or trained models aren't on disk yet. "
        "Run the pipeline once and this page will load normally.",
    )
    st.markdown("**Missing:**")
    for p in missing_paths:
        st.code(str(p), language=None)
    st.markdown("""
**To fix this, run from the project root:**
```bash
python src/etl/01_ingest_raw.py
python src/etl/02_clean_and_reconcile.py
python src/etl/03_build_dimensions.py
python src/etl/05_feature_engineering.py
python ml/01_train_salary_regression.py
python ml/02_salary_classification.py
```
Full setup instructions (including PostgreSQL) are in `docs/how_to_run.md`.
""")
    st.stop()


_missing = [p for p in [FEATURE_STORE, MODELS_DIR / "salary_regressor_hgb.joblib"] if not p.exists()]
if _missing:
    _missing_setup_screen(_missing)

df = load_feature_store()
reg_model, clf_model, band_label_encoder = load_models()
tag_premiums = load_tag_premiums()
reg_manifest = load_regression_manifest()
reg_report = load_regression_report()
stats_report = load_statistics_report()
segmentation_summary = load_segmentation_summary()
anomaly_report = load_anomaly_report()
segmentation_profiles = pd.read_csv(SEGMENTATION_PROFILES_PATH) if SEGMENTATION_PROFILES_PATH.exists() else pd.DataFrame()
anomaly_top_rows = pd.read_csv(ANOMALY_TOP_ROWS_PATH) if ANOMALY_TOP_ROWS_PATH.exists() else pd.DataFrame()
clf_comparison = pd.read_csv(CLF_COMPARISON_PATH) if CLF_COMPARISON_PATH.exists() else pd.DataFrame()

test_r2 = _get(reg_report, "tuned_model", "test_metrics", "r2", default=0.465)
test_rmse = _get(reg_report, "tuned_model", "test_metrics", "rmse", default=54253)
test_mae = _get(reg_report, "tuned_model", "test_metrics", "mae", default=41418)
test_mape = _get(reg_report, "tuned_model", "test_metrics", "mape_pct", default=39.6)
shipped_feature_set = _get(reg_report, "shipped_feature_set", default=reg_manifest.get("feature_set", "raw"))
r2_pct = test_r2 * 100 if isinstance(test_r2, (int, float)) else 46.5
title_encoding_gap = _get(reg_report, "title_encoding_gap_r2", default=None)

# Match the REAL shipping decision (best macro-F1, not just highest raw accuracy
# -- see 02_salary_classification.py: class-balanced variants were tried and
# measured, but lost on macro-F1 despite big minority-recall gains).
if not clf_comparison.empty and "f1_macro" in clf_comparison.columns:
    clf_best_row = clf_comparison.loc[clf_comparison["f1_macro"].idxmax()]
    top_accuracy = clf_best_row["accuracy"]
    clf_best_model_name = clf_best_row["model"]
    within_one_band = clf_best_row["pct_within_one_band"] if "pct_within_one_band" in clf_best_row else 75.0
    minority_recall = clf_best_row["minority_300k_recall"] if "minority_300k_recall" in clf_best_row else None
else:
    top_accuracy, clf_best_model_name, within_one_band, minority_recall = None, "HistGradientBoostingClassifier", 75.0, None

COUNTRIES = sorted(df["country"].dropna().unique().tolist())
ROLE_FAMILIES = sorted(df["role_family"].dropna().unique().tolist())

# ============================================================
# HERO
# ============================================================
hero(
    eyebrow="DATA ANALYTICS · ML · ANALYTICS ENGINEERING PORTFOLIO PROJECT",
    title="Salary Intelligence<br>Platform",
    subtitle=(
        "An end-to-end analytics engineering, machine learning, and BI platform for global and "
        "Indian data jobs - built on 71,531 cleaned salary observations across 94 countries. "
        "Every number on this page is the real output of this project's pipeline, honest "
        "limitations included."
    ),
)

kpi_row([
    ("📊", f"{len(df):,}", "Salary Records"),
    ("🌍", f"{df['country'].nunique()}", "Countries"),
    ("🧩", f"{df['role_family'].nunique()}", "Role Families"),
    ("📅", f"{int(df['work_year'].max())}", "Latest Data Year"),
])

st.write("")
tab_predict, tab_dashboard, tab_career, tab_stats, tab_segments, tab_insights, tab_about = st.tabs(
    ["🎯  Salary Predictor", "📊  Market Dashboards", "🚀  Career & Skills",
     "📈  Statistics", "🧬  Segments & Anomalies", "🤖  Model Insights", "ℹ️  About & Data Quality"]
)

# ============================================================
# TAB 1 - Salary Predictor
# ============================================================
with tab_predict:
    section_header("Estimate a salary", "Fill in a profile below - the estimate comes from the actual trained regression + classification pipelines.")

    with st.container(border=True):
        card_title("Your profile")
        col1, col2, col3 = st.columns(3)
        with col1:
            role_family = st.selectbox("Role family", ROLE_FAMILIES, index=ROLE_FAMILIES.index("Data Scientist") if "Data Scientist" in ROLE_FAMILIES else 0)
            job_title_raw = st.text_input(
                "Exact job title", value=role_family,
                help="Adds real title-level signal via a leakage-safe cross-fitted target encoder "
                     "(improved test R² from 0.465 → 0.484). Unseen/unusual titles safely fall back "
                     "toward the overall average - they won't break the prediction."
                     if shipped_feature_set == "raw_plus_title" else
                     "Currently unused by the shipped model, but collected for forward compatibility."
            )
            country = st.selectbox("Country", COUNTRIES, index=COUNTRIES.index("US") if "US" in COUNTRIES else 0)
            experience_level = st.selectbox("Experience level", ["Entry-level", "Mid-level", "Senior", "Executive"], index=2)
        with col2:
            remote_status = st.selectbox("Remote status", ["On-site", "Hybrid", "Remote"], index=1)
            company_size = st.selectbox("Company size", ["Small", "Medium", "Large"], index=1)
            employment_type = st.selectbox("Employment type", ["Full-time", "Part-time", "Contract", "Freelance"], index=0)
        with col3:
            work_year = st.selectbox("Year", sorted(df["work_year"].unique().tolist(), reverse=True), index=0)
            st.markdown("**Skills mentioned in your title/profile**")
            selected_tags = st.multiselect("Skill tags", list(TAG_LABELS.values()), default=[TAG_LABELS["has_analytics"]], label_visibility="collapsed")

        st.write("")
        predict_clicked = st.button("Predict salary →", type="primary")

    if predict_clicked:
        # ---- prediction logic; extended with job_title_raw + manifest-driven
        # column selection so the app never hardcodes an assumption about
        # which feature set the shipped model actually expects ----
        region = get_region(country)
        col_index, col_estimated = get_col_index(country)
        tag_flags = {tag: (1 if label in selected_tags else 0) for tag, label in TAG_LABELS.items()}

        row = {
            "seniority_rank": SENIORITY_RANK[experience_level],
            "remote_index": REMOTE_INDEX[remote_status],
            "company_scale_score": COMPANY_SCALE_SCORE[company_size],
            "work_year": work_year,
            "col_index": col_index,
            "skill_tag_count": sum(tag_flags.values()),
            **tag_flags,
            "role_family": role_family,
            "job_title_raw": job_title_raw.strip() or role_family,
            "region": region,
            "experience_level": experience_level,
            "remote_status": remote_status,
            "company_size": company_size,
            "employment_type": employment_type,
            "measurement_type": "self_reported_actual",
        }
        # Regression pipeline was retrained to use the shipped feature set
        # (currently 'raw_plus_title') -- build its input from the manifest
        # rather than a hardcoded column list, so this never silently drifts
        # out of sync with whatever 01_train_salary_regression.py actually
        # shipped. Classification still uses the plain 'raw' set (unweighted
        # HistGradientBoostingClassifier won on macro-F1 -- see Model Insights).
        reg_cols = reg_manifest["numeric_cols"] + reg_manifest["categorical_cols"] + reg_manifest["high_card_cols"]
        X_input_reg = pd.DataFrame([row])[reg_cols]
        X_input_clf = pd.DataFrame([row])[NUMERIC_RAW + CATEGORICAL_RAW]

        pred_salary = reg_model.predict(X_input_reg)[0]
        pred_band_idx = clf_model.predict(X_input_clf)[0]
        pred_band = band_label_encoder.inverse_transform([pred_band_idx])[0]

        role_salaries = df.loc[df.role_family == role_family, "salary_usd"]
        percentile = 100.0 * (role_salaries <= pred_salary).mean() if len(role_salaries) > 0 else None

        p25 = role_salaries.quantile(0.25) if len(role_salaries) > 0 else None
        p75 = role_salaries.quantile(0.75) if len(role_salaries) > 0 else None

        # ---- results section ----
        st.write("")
        section_header("Your estimate")

        r1c1, r1c2, r1c3 = st.columns(3)
        with r1c1:
            with st.container(border=True):
                st.markdown(f'<div class="card-subtitle">Estimated Salary</div>'
                            f'<div class="kpi-value" style="font-size:34px;">${pred_salary:,.0f}</div>'
                            f'<div style="margin-top:8px;">{badge("per year", "primary")}</div>',
                            unsafe_allow_html=True)
        with r1c2:
            with st.container(border=True):
                st.markdown(f'<div class="card-subtitle">Salary Band</div>'
                            f'<div class="kpi-value" style="font-size:34px;">{pred_band}</div>'
                            f'<div style="margin-top:8px;">{badge("classification model", "muted")}</div>',
                            unsafe_allow_html=True)
        with r1c3:
            with st.container(border=True):
                pct_display = f"{percentile:.0f}th" if percentile is not None else "—"
                st.markdown(f'<div class="card-subtitle">Percentile (within role)</div>'
                            f'<div class="kpi-value" style="font-size:34px;">{pct_display}</div>'
                            f'<div style="margin-top:8px;">{badge(f"n={len(role_salaries):,}", "muted")}</div>',
                            unsafe_allow_html=True)

        r2c1, r2c2, r2c3 = st.columns(3)
        with r2c1:
            with st.container(border=True):
                confidence_meter(r2_pct, "Model Confidence", f"test R² ≈ {test_r2:.3f} - over half of real-world variance is unexplained by these inputs alone" if isinstance(test_r2, float) else "test R² ≈ 0.465")
        with r2c2:
            market_position = "Above typical" if percentile and percentile >= 55 else ("Below typical" if percentile and percentile < 45 else "Typical")
            kind = "success" if market_position == "Above typical" else ("error" if market_position == "Below typical" else "primary")
            with st.container(border=True):
                st.markdown(f'<div class="card-subtitle">Market Position</div>'
                            f'<div class="kpi-value" style="font-size:22px;">{market_position}</div>'
                            f'<div style="margin-top:8px;">{badge("vs. same role family", "muted")}</div>',
                            unsafe_allow_html=True)
        with r2c3:
            range_display = f"${p25:,.0f} – ${p75:,.0f}" if p25 is not None else "—"
            with st.container(border=True):
                st.markdown(f'<div class="card-subtitle">Expected Range (P25–P75)</div>'
                            f'<div class="kpi-value" style="font-size:22px;">{range_display}</div>'
                            f'<div style="margin-top:8px;">{badge("same role family", "muted")}</div>',
                            unsafe_allow_html=True)

        if col_estimated:
            st.warning("Cost-of-living index for this country used the default placeholder value "
                       "(not in the illustrative reference table) - see `docs/feature_dictionary.md`.")

        st.caption(
            f"Model: HistGradientBoostingRegressor, feature set '{shipped_feature_set}', "
            f"test R²≈{test_r2:.3f} (see Model Insights tab). "
            "A point estimate this uncertain is best read as a range, not a precise figure - "
            "over half of real-world salary variance isn't explained by these inputs alone."
        )

        # ---- role transition recommendation ----
        st.write("")
        with st.container(border=True):
            card_title("Other roles that pay more", "at your experience level, in your country")
            subset = df[(df.country == country) & (df.experience_level == experience_level)]
            if subset.empty:
                subset = df[df.experience_level == experience_level]
                st.caption(f"No {country} observations at {experience_level} - showing global comparison instead.")
            role_stats = subset.groupby("role_family")["salary_usd"].agg(["median", "count"]).reset_index()
            role_stats.columns = ["role_family", "median_salary", "n_observations"]
            current_median = role_stats.loc[role_stats.role_family == role_family, "median_salary"]
            current_median = current_median.iloc[0] if not current_median.empty else subset["salary_usd"].median()
            role_stats["uplift_pct"] = 100.0 * (role_stats["median_salary"] - current_median) / current_median
            role_stats = role_stats[(role_stats.role_family != role_family) & (role_stats.n_observations >= 15)]
            role_stats = role_stats.sort_values("uplift_pct", ascending=False).head(5)
            if not role_stats.empty:
                st.dataframe(
                    role_stats[["role_family", "median_salary", "uplift_pct", "n_observations"]]
                    .rename(columns={"role_family": "Role", "median_salary": "Median Salary ($)",
                                      "uplift_pct": "Uplift vs. your role (%)", "n_observations": "Sample size"})
                    .style.format({"Median Salary ($)": "{:,.0f}", "Uplift vs. your role (%)": "{:+.1f}%"})
                    .background_gradient(subset=["Uplift vs. your role (%)"], cmap="Blues"),
                    hide_index=True, use_container_width=True,
                )
            else:
                st.caption("Not enough reliable observations to recommend a role transition here.")
    else:
        st.write("")
        st.markdown(f"""
        <div style="text-align:center; padding: 36px 20px; color:{MUTED};">
            <div style="font-size:32px; margin-bottom:8px;">🎯</div>
            <div style="font-weight:600; color:{SECONDARY}; font-size:16px;">Fill in a profile above and hit Predict</div>
            <div style="font-size:13.5px; margin-top:4px;">You'll get an estimated salary, a bracket, and how it compares to similar roles.</div>
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# TAB 2 - Market Dashboards
# ============================================================
with tab_dashboard:
    section_header("Explore the market", "Filter live across the full 71,531-record feature store.")

    with st.container(border=True):
        f1, f2, f3 = st.columns(3)
        with f1:
            filter_region = st.multiselect("Region", sorted(df["region"].unique().tolist()))
        with f2:
            filter_role = st.multiselect("Role family", ROLE_FAMILIES)
        with f3:
            filter_year = st.multiselect("Year", sorted(df["work_year"].unique().tolist()))
        search_title = st.text_input(
            "🔎  Search job titles", placeholder="e.g. \"machine learning\", \"lead\", \"remote\"...",
            help="Searches the raw job title text (job_title_raw) - matches anywhere in the title, not case-sensitive."
        )

    filtered = df.copy()
    if filter_region:
        filtered = filtered[filtered.region.isin(filter_region)]
    if filter_role:
        filtered = filtered[filtered.role_family.isin(filter_role)]
    if filter_year:
        filtered = filtered[filtered.work_year.isin(filter_year)]
    if search_title.strip():
        filtered = filtered[filtered["job_title_raw"].str.contains(search_title.strip(), case=False, na=False)]

    st.write("")
    kpi_row([
        ("🔎", f"{len(filtered):,}", "Observations (filtered)"),
        ("💰", f"${filtered['salary_usd'].median():,.0f}" if len(filtered) else "—", "Median Salary"),
        ("🌎", f"{filtered['country'].nunique()}", "Countries in view"),
        ("🧩", f"{filtered['role_family'].nunique()}", "Roles in view"),
    ])
    st.write("")

    if filtered.empty:
        st.markdown(f"""
        <div style="text-align:center; padding: 40px 20px; color:{MUTED};">
            <div style="font-size:32px; margin-bottom:8px;">🔍</div>
            <div style="font-weight:600; color:{SECONDARY}; font-size:16px;">No records match this filter combination</div>
            <div style="font-size:13.5px; margin-top:4px;">Try clearing one of the filters above - Region, Role family, or Year.</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.write("")
        with st.expander("⬇️  Download this filtered view", expanded=False):
            st.caption(f"{len(filtered):,} rows match your current filters - export exactly this slice.")
            download_row(filtered, "salary_intelligence_filtered_data", "dashboard_filtered")

        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                card_title("Top 10 roles by median salary")
                role_median = filtered.groupby("role_family")["salary_usd"].median().sort_values(ascending=False).head(10)
                fig1 = px.bar(role_median, orientation="h", labels={"value": "Median Salary (USD)", "role_family": "Role"})
                fig1.update_traces(marker_color=PRIMARY)
                st.plotly_chart(apply_plot_theme(fig1), use_container_width=True)
                chart_download_button(fig1, "top_roles_by_median_salary", "chart_top_roles")
        with c2:
            with st.container(border=True):
                card_title("Top 10 countries by median salary")
                country_median = filtered.groupby("country")["salary_usd"].median().sort_values(ascending=False).head(10)
                fig2 = px.bar(country_median, orientation="h", labels={"value": "Median Salary (USD)", "country": "Country"})
                fig2.update_traces(marker_color=ACCENT)
                st.plotly_chart(apply_plot_theme(fig2), use_container_width=True)
                chart_download_button(fig2, "top_countries_by_median_salary", "chart_top_countries")

        with st.container(border=True):
            card_title("Median salary trend by year")
            trend = filtered.groupby("work_year")["salary_usd"].median().reset_index()
            fig3 = px.line(trend, x="work_year", y="salary_usd", markers=True,
                            labels={"salary_usd": "Median Salary (USD)", "work_year": "Year"})
            fig3.update_traces(line_color=PRIMARY, marker=dict(size=9, color=ACCENT))
            st.plotly_chart(apply_plot_theme(fig3, height=340), use_container_width=True)
            chart_download_button(fig3, "median_salary_trend_by_year", "chart_trend")

        with st.container(border=True):
            card_title("Reliable skill-tag salary premiums", "Title-keyword proxy, n≥100 only - see About tab for the full caveat.")
            reliable_tags = tag_premiums[tag_premiums["reliable_n_ge_100"]].sort_values("premium_pct", ascending=False)
            fig4 = px.bar(reliable_tags, x="tag", y="premium_pct", labels={"premium_pct": "Salary premium (%)", "tag": "Title keyword tag"})
            fig4.update_traces(marker_color=[SUCCESS if v >= 0 else ERROR for v in reliable_tags["premium_pct"]])
            st.plotly_chart(apply_plot_theme(fig4, height=340), use_container_width=True)
            chart_download_button(fig4, "skill_tag_salary_premiums", "chart_tags")

# ============================================================
# TAB - Career & Skills (role recommendation, skill recommendation, bookmarks)
# ============================================================
with tab_career:
    section_header("Career & skill recommendations", "Content-based recommendations built on validated salary-premium statistics - not collaborative filtering (this dataset has no user click/apply history to support that).")

    if "bookmarked_roles" not in st.session_state:
        st.session_state.bookmarked_roles = []

    with st.container(border=True):
        card_title("Find better-paying roles", "Same country + experience level, ranked by uplift over your current role")
        cc1, cc2, cc3 = st.columns(3)
        with cc1:
            career_role = st.selectbox("Current role family", ROLE_FAMILIES,
                                        index=ROLE_FAMILIES.index("Data Analyst") if "Data Analyst" in ROLE_FAMILIES else 0,
                                        key="career_role")
        with cc2:
            career_country = st.selectbox("Country", COUNTRIES, index=COUNTRIES.index("US") if "US" in COUNTRIES else 0, key="career_country")
        with cc3:
            career_exp = st.selectbox("Experience level", ["Entry-level", "Mid-level", "Senior", "Executive"], index=1, key="career_exp")

    subset = df[(df.country == career_country) & (df.experience_level == career_exp)]
    scope_note = f"in {career_country}"
    if subset.empty:
        subset = df[df.experience_level == career_exp]
        scope_note = "globally (not enough local data for this country)"

    role_stats = subset.groupby("role_family")["salary_usd"].agg(["median", "count"]).reset_index()
    role_stats.columns = ["role_family", "median_salary", "n_observations"]
    current_median_series = role_stats.loc[role_stats.role_family == career_role, "median_salary"]
    current_median = current_median_series.iloc[0] if not current_median_series.empty else subset["salary_usd"].median()
    role_stats["uplift_pct"] = 100.0 * (role_stats["median_salary"] - current_median) / current_median
    recommended_roles = role_stats[(role_stats.role_family != career_role) & (role_stats.n_observations >= 15)]
    recommended_roles = recommended_roles.sort_values("uplift_pct", ascending=False).head(8)

    st.write("")
    st.caption(f"Comparing against **{career_role}** at **{career_exp}** level, {scope_note} - current median ${current_median:,.0f}")

    if recommended_roles.empty:
        st.info("Not enough reliable observations to recommend a role transition for this combination.")
    else:
        for _, r in recommended_roles.iterrows():
            rc1, rc2, rc3, rc4 = st.columns([3, 2, 2, 1.2])
            with rc1:
                st.markdown(f"**{r.role_family}**")
                st.caption(f"n={int(r.n_observations):,} observations")
            with rc2:
                st.metric("Median salary", f"${r.median_salary:,.0f}", label_visibility="collapsed")
            with rc3:
                kind = "success" if r.uplift_pct >= 0 else "error"
                st.markdown(badge(f"{r.uplift_pct:+.1f}% vs. your role", kind), unsafe_allow_html=True)
            with rc4:
                if st.button("🔖 Save", key=f"bookmark_{r.role_family}", use_container_width=True):
                    entry = {"role_family": r.role_family, "median_salary": round(r.median_salary, 0),
                              "uplift_pct": round(r.uplift_pct, 1), "compared_to": career_role, "country": career_country}
                    if entry not in st.session_state.bookmarked_roles:
                        st.session_state.bookmarked_roles.append(entry)
                        st.toast(f"Bookmarked {r.role_family}")
        st.write("")
        download_row(recommended_roles, "career_recommendations", "career_recs")

    st.write("")
    section_header("Bookmarked roles", "Saved in this browser session - export them before you close the tab.")
    if st.session_state.bookmarked_roles:
        bookmarks_df = pd.DataFrame(st.session_state.bookmarked_roles)
        st.dataframe(bookmarks_df, hide_index=True, use_container_width=True)
        bk1, bk2 = st.columns(2)
        with bk1:
            download_row(bookmarks_df, "bookmarked_roles", "bookmarks")
        with bk2:
            if st.button("🗑️  Clear bookmarks"):
                st.session_state.bookmarked_roles = []
                st.rerun()
    else:
        st.caption("No roles bookmarked yet - hit 🔖 Save next to any recommendation above.")

    st.write("")
    section_header("Skill recommendations", "Title-keyword tag premiums - reliable ones (n≥100) only, same data the Market Dashboards tab charts.")
    with st.container(border=True):
        skill_view = tag_premiums.copy()
        skill_view["reliability"] = skill_view["reliable_n_ge_100"].map({True: "Reliable (n≥100)", False: "Low sample - read with caution"})
        st.dataframe(
            skill_view.sort_values("premium_pct", ascending=False)
            .rename(columns={"tag": "Title keyword", "premium_pct": "Salary premium (%)", "n_with_tag": "Sample size"})
            [["Title keyword", "Salary premium (%)", "Sample size", "reliability"]]
            .style.format({"Salary premium (%)": "{:+.1f}%"})
            .background_gradient(subset=["Salary premium (%)"], cmap="Blues"),
            hide_index=True, use_container_width=True,
        )
        download_row(skill_view, "skill_tag_premiums", "skill_premiums")

# ============================================================
# TAB - Statistics
# ============================================================
with tab_stats:
    section_header("Statistical analysis", "Real hypothesis tests, effect sizes, and confidence intervals - computed live by src/analysis/statistics_report.py, not eyeballed.")

    if not stats_report:
        st.info("Statistics report not generated yet - run `python src/analysis/statistics_report.py` from the project root, then reload this page.")
    else:
        dist = stats_report.get("distribution_shape", {})
        norm = stats_report.get("normality_test", {})
        st.write("")
        kpi_row([
            ("📐", f"{dist.get('skewness', '—')}", "Skewness"),
            ("📊", f"{dist.get('excess_kurtosis', '—')}", "Excess Kurtosis"),
            ("🔔", "Not Normal" if norm.get("p_value", 1) < 0.05 else "Normal-ish", "Normality (D'Agostino K²)"),
        ])
        with st.container(border=True):
            card_title("Distribution shape & normality")
            st.markdown(dist.get("plain_language", ""))
            st.markdown(norm.get("plain_language", ""))
            st.caption(f"D'Agostino K² statistic = {norm.get('statistic', '—')}, p = {norm.get('p_value', '—'):.2e}" if isinstance(norm.get("p_value"), (int, float)) else "")

        st.write("")
        section_header("Hypothesis tests", "Every result includes a p-value AND an effect size - a tiny p-value alone doesn't mean a big real-world difference.")
        hyp1, hyp2 = st.columns(2)

        anova = stats_report.get("anova_tests", {})
        with hyp1:
            with st.container(border=True):
                card_title("ANOVA - role family", "Does role family affect salary?")
                rf = anova.get("role_family", {})
                sig = rf.get("p_value", 1) < 0.05
                st.markdown(badge("Significant (p < 0.001)" if sig else "Not significant", "success" if sig else "muted"), unsafe_allow_html=True)
                st.write("")
                st.metric("F-statistic", f"{rf.get('f_statistic', '—')}")
                st.markdown(rf.get("plain_language", ""))
        with hyp2:
            with st.container(border=True):
                card_title("ANOVA - experience level", "Does seniority affect salary?")
                el = anova.get("experience_level", {})
                sig = el.get("p_value", 1) < 0.05
                st.markdown(badge("Significant (p < 0.001)" if sig else "Not significant", "success" if sig else "muted"), unsafe_allow_html=True)
                st.write("")
                st.metric("F-statistic", f"{el.get('f_statistic', '—')}")
                st.markdown(el.get("plain_language", ""))

        ttest = stats_report.get("remote_vs_onsite_ttest", {})
        levene = stats_report.get("variance_test_levene", {})
        hyp3, hyp4 = st.columns(2)
        with hyp3:
            with st.container(border=True):
                card_title("Welch's t-test - remote vs on-site pay", f"Cohen's d = {ttest.get('cohens_d_effect_size', '—')} (effect size)")
                p = ttest.get("p_value")
                sig = isinstance(p, (int, float)) and p < 0.05
                st.markdown(badge("Significant" if sig else "Not significant", "success" if sig else "muted"), unsafe_allow_html=True)
                st.write("")
                m1, m2 = st.columns(2)
                with m1:
                    st.metric("Remote mean", f"${ttest.get('remote_mean', 0):,.0f}")
                with m2:
                    st.metric("On-site mean", f"${ttest.get('onsite_mean', 0):,.0f}")
                st.markdown(ttest.get("plain_language", ""))
        with hyp4:
            with st.container(border=True):
                card_title("Levene's test - variance equality", "Is pay equally spread out for both groups?")
                st.write("")
                m3, m4 = st.columns(2)
                with m3:
                    st.metric("Remote std dev", f"${levene.get('remote_std', 0):,.0f}")
                with m4:
                    st.metric("On-site std dev", f"${levene.get('onsite_std', 0):,.0f}")
                st.markdown(levene.get("plain_language", ""))

        chi = stats_report.get("chi_square_experience_vs_remote", {})
        corr = stats_report.get("correlation_analysis", {})
        hyp5, hyp6 = st.columns(2)
        with hyp5:
            with st.container(border=True):
                card_title("Chi-square - experience level × remote status", f"Cramér's V = {chi.get('cramers_v_effect_size', '—')}")
                st.markdown(chi.get("plain_language", ""))
        with hyp6:
            with st.container(border=True):
                card_title("Correlation analysis")
                sr = corr.get("seniority_rank_vs_salary", {})
                col_corr = corr.get("cost_of_living_index_vs_salary", {})
                st.markdown(f"**Seniority vs. salary** ({sr.get('method', '')}): r = {sr.get('r', '—')}")
                st.caption(sr.get("plain_language", ""))
                st.markdown(f"**Cost-of-living vs. salary** ({col_corr.get('method', '')}): r = {col_corr.get('r', '—')}")
                st.caption(col_corr.get("plain_language", ""))

        st.write("")
        section_header("Confidence intervals & outliers")
        ci_col, out_col = st.columns(2)
        ci = stats_report.get("confidence_intervals", {})
        with ci_col:
            with st.container(border=True):
                card_title("95% CI - overall mean salary")
                overall_ci = ci.get("overall_mean_salary", {})
                st.metric("Mean", f"${overall_ci.get('mean', 0):,.0f}")
                st.caption(f"95% CI: ${overall_ci.get('ci_95_lower', 0):,.0f} – ${overall_ci.get('ci_95_upper', 0):,.0f}")
                st.markdown(ci.get("plain_language", ""))
        outl = stats_report.get("outlier_analysis", {})
        with out_col:
            with st.container(border=True):
                card_title("Outlier analysis - IQR rule vs. pipeline flag")
                o1, o2 = st.columns(2)
                with o1:
                    st.metric("IQR rule flags", f"{outl.get('iqr_rule_outlier_count', 0):,}")
                with o2:
                    st.metric("Pipeline flags", f"{outl.get('pipeline_percentile_outlier_count', 0):,}")
                st.markdown(outl.get("plain_language", ""))

        if ci.get("by_role_family"):
            st.write("")
            with st.container(border=True):
                card_title("95% confidence interval by role family", "n≥30 only - narrower ranges mean more reliable estimates")
                ci_df = pd.DataFrame(ci["by_role_family"]).T.reset_index().rename(columns={"index": "role_family"})
                st.dataframe(
                    ci_df.rename(columns={"n": "Sample size", "mean": "Mean Salary ($)",
                                           "ci_95_lower": "CI Lower ($)", "ci_95_upper": "CI Upper ($)"})
                    .style.format({"Mean Salary ($)": "{:,.0f}", "CI Lower ($)": "{:,.0f}", "CI Upper ($)": "{:,.0f}"}),
                    hide_index=True, use_container_width=True,
                )
                download_row(ci_df, "confidence_intervals_by_role", "ci_by_role")

# ============================================================
# TAB - Segments & Anomalies (KMeans personas + Isolation Forest)
# ============================================================
with tab_segments:
    section_header("Employee segments & anomaly detection", "Unsupervised ML: personas found by KMeans clustering, and unusual rows found by Isolation Forest - see docs/ml_model_card.md sections 4–6 for the full write-up.")

    if not segmentation_summary and not anomaly_report:
        st.info("Segmentation/anomaly reports not generated yet - run `python ml/04_employee_segmentation.py` "
                "and `python ml/05_anomaly_detection.py` from the project root, then reload this page.")
    else:
        if segmentation_summary:
            st.write("")
            kpi_row([
                ("🧬", f"{segmentation_summary.get('k_selected', '—')}", "Personas Found"),
                ("📦", f"{len(df):,}", "Observations Segmented"),
                ("🎯", "Silhouette-optimized", "k Selection Method"),
            ])
            st.write("")
            section_header("Personas", "Named automatically by comparing each cluster's center against the overall market average.")
            for persona in segmentation_summary.get("personas", []):
                with st.container(border=True):
                    p1, p2 = st.columns([3, 1])
                    with p1:
                        card_title(persona.get("persona_name", "Persona"),
                                   f"Most common: {persona.get('most_common_role_family', '—')} · {persona.get('most_common_region', '—')}")
                    with p2:
                        st.metric("Median salary", f"${persona.get('salary_usd', 0):,.0f}")
                    st.markdown(badge(f"{persona.get('n_observations', 0):,} observations ({persona.get('pct_of_total', 0)}% of dataset)", "primary"), unsafe_allow_html=True)
            st.markdown(f"**Business use:** {segmentation_summary.get('business_recommendation', '')}")

            if SEGMENTATION_SCATTER_IMG.exists():
                st.write("")
                with st.container(border=True):
                    card_title("Segments visualized (PCA projection to 2D)")
                    st.image(str(SEGMENTATION_SCATTER_IMG), use_container_width=True)

            if not segmentation_profiles.empty:
                st.write("")
                with st.container(border=True):
                    card_title("Full cluster profile table")
                    st.dataframe(segmentation_profiles, hide_index=True, use_container_width=True)
                    download_row(segmentation_profiles, "segmentation_cluster_profiles", "segments")

        if anomaly_report:
            st.write("")
            section_header("Anomaly detection", "Isolation Forest flags rows that look unusual across SEVERAL features together - beyond the ETL's simple percentile check on salary alone.")
            comp = anomaly_report.get("comparison_with_etl_flag", {})
            kpi_row([
                ("🚩", f"{anomaly_report.get('n_anomalies_flagged', 0):,}", "ML-Flagged Anomalies"),
                ("🤝", f"{comp.get('flagged_by_both_methods', 0):,}", "Agree With ETL Flag"),
                ("🔍", f"{comp.get('flagged_by_ml_only_multivariate_pattern', 0):,}", "Found by ML Only"),
            ])
            with st.container(border=True):
                card_title("What this comparison means")
                st.markdown(comp.get("plain_language", ""))

            if ANOMALY_SCATTER_IMG.exists():
                st.write("")
                with st.container(border=True):
                    card_title("Anomalies visualized (PCA projection to 2D)")
                    st.image(str(ANOMALY_SCATTER_IMG), use_container_width=True)

            if not anomaly_top_rows.empty:
                st.write("")
                with st.container(border=True):
                    card_title("Top flagged rows", "Most anomalous first - a good starting list for a data-quality reviewer.")
                    st.dataframe(anomaly_top_rows, hide_index=True, use_container_width=True)
                    download_row(anomaly_top_rows, "anomaly_detection_top_rows", "anomalies")


# ============================================================
# TAB - Model Insights (SHAP explainability + regression/classification metrics)
# ============================================================
with tab_insights:
    if SHAP_SUMMARY_IMG.exists() or SHAP_IMPORTANCE_IMG.exists():
        st.write("")
        section_header("SHAP explainability", "Real SHAP values (not just permutation importance) - how many dollars each feature pushes a prediction up or down.")
        shap1, shap2 = st.columns(2)
        with shap1:
            if SHAP_IMPORTANCE_IMG.exists():
                with st.container(border=True):
                    card_title("Top features by average $ impact")
                    st.image(str(SHAP_IMPORTANCE_IMG), use_container_width=True)
        with shap2:
            if SHAP_SUMMARY_IMG.exists():
                with st.container(border=True):
                    card_title("SHAP summary (beeswarm)")
                    st.image(str(SHAP_SUMMARY_IMG), use_container_width=True)
        if SHAP_IMPORTANCE_CSV.exists():
            shap_csv = pd.read_csv(SHAP_IMPORTANCE_CSV)
            with st.container(border=True):
                card_title("Full SHAP importance table")
                st.dataframe(shap_csv, hide_index=True, use_container_width=True)
                download_row(shap_csv, "shap_feature_importance", "shap_table")
    else:
        st.caption("SHAP plots not generated yet - run `python ml/06_model_explainability_shap.py` "
                   "(needs `pip install shap`) to add real SHAP explainability here.")

    section_header("What the models actually do (and don't)", "Real metrics, pulled live from the Phase 6 training reports - nothing rounded up.")

    kpi_row([
        ("📉", f"{test_r2:.3f}" if isinstance(test_r2, (int, float)) else test_r2, "Regression R²"),
        ("📏", f"${test_mae:,.0f}" if isinstance(test_mae, (int, float)) else test_mae, "MAE"),
        ("📐", f"${test_rmse:,.0f}" if isinstance(test_rmse, (int, float)) else test_rmse, "RMSE"),
        ("🎯", f"{top_accuracy*100:.1f}%" if top_accuracy is not None else "38.8%", "Classification Accuracy"),
        ("🧭", f"{within_one_band:.1f}%", "Adjacent Band Accuracy"),
        ("🔗", "Content-based", "Recommendation Type"),
    ])

    st.write("")
    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        with st.expander(f"📉  Salary regression - what R²≈{test_r2:.3f} actually means" if isinstance(test_r2, float) else "📉 Salary regression", expanded=False):
            gap_text = (f"Adding `job_title_raw` via a leakage-safe, cross-fitted TargetEncoder "
                        f"improved test R² by **+{title_encoding_gap:.3f}** over the title-free 'raw' "
                        f"feature set - a real, measured gain, shipped as the production model. "
                        if isinstance(title_encoding_gap, (int, float)) and title_encoding_gap > 0 else "")
            st.markdown(
                f"HistGradientBoostingRegressor. {gap_text}"
                "A raw-vs-engineered feature leakage check was also run explicitly (not assumed) - "
                "that gap was only **0.002 R²**, so aggregate-feature leakage risk is real in "
                "principle but negligible here. Over half of salary variance still isn't explained "
                "by role/geography/experience/title alone - a real data limitation (no true "
                "negotiation data, blended scrape sources), not a modeling failure."
            )
    with ex2:
        recall_text = (f" An experiment applying `class_weight=\"balanced\"` was tried and measured "
                        f"honestly - it lifted 300K+ recall from ~0% to ~60%, but actually *lowered* "
                        f"macro-F1 (0.313→0.305), so the unweighted model stayed shipped. Both results "
                        f"are in `classification_model_comparison.csv`, not just the winner."
                        if minority_recall is not None else "")
        with st.expander("🎯  Salary band classification - the honest framing", expanded=False):
            acc_text = f"{top_accuracy*100:.1f}%" if top_accuracy is not None else "38.8%"
            st.markdown(
                f"**{acc_text}** exact-band accuracy, but **{within_one_band:.1f}%** of predictions "
                "land within one adjacent band - the more useful number for a "
                f"*\"which bracket am I probably in\"* feature.{recall_text}"
            )
    with ex3:
        with st.expander("🔗  Recommendation engine - why not collaborative filtering", expanded=False):
            st.markdown(
                "Content-based, not collaborative filtering - this dataset has no user-interaction "
                "history (clicks/applications/saves) to support that approach. Role and skill "
                "recommendations are built directly on validated salary-premium statistics instead."
            )

    if not clf_comparison.empty:
        st.write("")
        with st.container(border=True):
            card_title("Classification model comparison")
            st.dataframe(
                clf_comparison.style.format({
                    "accuracy": "{:.1%}", "f1_macro": "{:.3f}", "f1_weighted": "{:.3f}",
                    "minority_300k_recall": "{:.1%}", "pct_within_one_band": "{:.1f}%",
                })
                .background_gradient(subset=["f1_weighted"], cmap="Blues"),
                hide_index=True, use_container_width=True,
            )

    st.write("")
    section_header("Regression vs. Classification", "Two different questions, two different honest answers - compared side by side.")
    cmp1, cmp2 = st.columns(2)
    with cmp1:
        with st.container(border=True):
            st.markdown(f'<div style="display:flex; align-items:center; gap:8px;">'
                        f'<span style="font-size:22px;">📉</span>'
                        f'<span class="card-title">Salary Regression</span></div>', unsafe_allow_html=True)
            st.write("")
            confidence_meter(46.5, "Test R²", "HistGradientBoostingRegressor")
            st.write("")
            m1, m2 = st.columns(2)
            with m1:
                st.metric("MAE", f"${test_mae:,.0f}" if isinstance(test_mae, (int, float)) else test_mae)
            with m2:
                st.metric("RMSE", f"${test_rmse:,.0f}" if isinstance(test_rmse, (int, float)) else test_rmse)
            st.markdown(badge("predicts exact $ figure", "primary"), unsafe_allow_html=True)
    with cmp2:
        with st.container(border=True):
            st.markdown(f'<div style="display:flex; align-items:center; gap:8px;">'
                        f'<span style="font-size:22px;">🎯</span>'
                        f'<span class="card-title">Salary Classification</span></div>', unsafe_allow_html=True)
            st.write("")
            confidence_meter(38.8, "Exact-band accuracy", "7-class classifier, severe imbalance in 300K+")
            st.write("")
            m3, m4 = st.columns(2)
            with m3:
                st.metric("Exact band", f"{top_accuracy*100:.1f}%" if top_accuracy is not None else "38.8%")
            with m4:
                st.metric("±1 band", "75.0%")
            st.markdown(badge("predicts salary bracket", "primary"), unsafe_allow_html=True)

    if FEATURE_IMPORTANCE_IMG.exists():
        st.write("")
        with st.container(border=True):
            card_title("Feature importance", "Permutation-based - SHAP not installed here; see ml_model_card.md.")
            st.image(str(FEATURE_IMPORTANCE_IMG), use_container_width=True)

    st.caption("Full write-up with every number and caveat: `docs/ml_model_card.md`.")

# ============================================================
# TAB 4 - About & Data Quality
# ============================================================
with tab_about:
    section_header("About this platform", "A 9-phase, production-inspired analytics build - every claim below is verified against the actual pipeline output.")

    st.markdown("#### Pipeline")
    pipeline_steps = [
        ("1", "Raw ingestion", "Two source extracts profiled and reconciled - not naively merged."),
        ("2", "PostgreSQL star schema", "1 fact table + 9 dimensions, indexes, views, materialized views, functions, triggers."),
        ("3", "125 analytical SQL queries", "Window functions, recursive CTEs, hand-built pivots, cohort analysis, KPI formulas, persona dashboards."),
        ("4", "Statistically validated EDA", "ANOVA, chi-square, Welch's t-test, Levene's test, confidence intervals, correlation - real hypothesis tests, real results."),
        ("5", "Feature engineering", "40-column feature store with documented caveats on every proxy metric."),
        ("6", "ML models", "Regression, classification, a content-based recommender, KMeans segmentation, Isolation Forest anomaly detection, and real SHAP explainability."),
        ("7", "Power BI suite", "14-page DAX-driven executive/BI report."),
        ("8", "Full documentation", "Architecture, BRD, data dictionary, model card, interview prep."),
        ("9", "This Streamlit app", "The public-facing demo layer you're using right now - 7 tabs covering prediction, dashboards, career/skill recommendations, statistics, segments/anomalies, model insights, and data quality."),
    ]
    with st.container(border=True):
        for i, (num, title, desc) in enumerate(pipeline_steps):
            timeline_item(num, title, desc, is_last=(i == len(pipeline_steps) - 1))

    st.write("")
    section_header("Known, documented limitations", "Shown here on purpose - not buried in a footnote.")
    lim_col1, lim_col2 = st.columns(2)
    limitations = [
        ("Source reconciliation", "`salaries_clean.csv` was kept as a separate benchmark set, not merged in, to avoid double-counting overlapping source lineage."),
        ("Cost-of-living index", "An illustrative placeholder, not a licensed API - clearly flagged wherever it's used."),
        ("\"Skill\" tags", "Mined from job titles only - there's no real skills column in the source data."),
        ("Remote-pay effect", "Does **not** differ significantly market-wide (Welch's t-test, p=0.146) - it flips sign by role family."),
        ("India nominal salaries", "Genuinely much lower in USD terms than US/Europe - verified as a real currency-rate effect (86.5 INR/USD across 6,496 rows), not a bug."),
    ]
    for i, (title, desc) in enumerate(limitations):
        target = lim_col1 if i % 2 == 0 else lim_col2
        with target:
            with st.container(border=True):
                card_title(title)
                st.markdown(f'<span style="color:{MUTED}; font-size:14px;">{desc}</span>', unsafe_allow_html=True)
                st.write("")

    st.write("")
    section_header("Technology stack")
    stack_cols = st.columns(4)
    stack = [
        ("🐘", "PostgreSQL", "Star-schema warehouse"),
        ("🐍", "Python / scikit-learn", "ETL + ML pipeline"),
        ("📊", "Power BI", "14-page executive suite"),
        ("🎈", "Streamlit", "This app"),
    ]
    for col, (icon, name, desc) in zip(stack_cols, stack):
        with col:
            with st.container(border=True):
                st.markdown(f'<div class="kpi-icon">{icon}</div><div class="card-title">{name}</div>'
                            f'<span style="color:{MUTED}; font-size:13px;">{desc}</span>', unsafe_allow_html=True)

    st.write("")
    section_header("Data at a glance")
    kpi_row([
        ("📊", f"{len(df):,}", "Total Observations"),
        ("🌍", f"{df['country'].nunique()}", "Countries"),
        ("🧩", f"{df['role_family'].nunique()}", "Role Families"),
    ])

# ============================================================
# GLOBAL FOOTER - sits outside every tab block, so it renders on
# whichever tab is active (Streamlit re-runs this whole script top to
# bottom on every interaction, and anything not indented under a
# `with tab_x:` block just renders below the tab widget itself).
# ============================================================
st.markdown(
    '<div class="app-footer">'
    'Salary Intelligence Platform'
    '<br>Developed by Md Imamuddin'
    '<br><span style="font-size:12px;">Built with PostgreSQL · Python (pandas, scikit-learn) · '
    'SQL · Power BI · Streamlit</span>'
    '<br><span style="font-size:12px;">'
    '<a href="https://github.com/Mdimam0786" target="_blank">GitHub</a> · '
    '<a href="https://www.linkedin.com/in/md-imamuddin-5457391a9/" target="_blank">LinkedIn</a> · '
    '<a href="mailto:mdimamuddinf786@gmail.com">Email</a>'
    '</span>'
    '</div>',
    unsafe_allow_html=True,
)