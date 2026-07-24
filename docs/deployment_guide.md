# Deployment Guide

Three deployment targets, in order of how much of this you'll actually do:
(1) run everything locally, (2) push to GitHub, (3) deploy the public
Streamlit demo (Phase 9).

## 1. Local environment

```bash
git clone <your-repo-url>   # or just cd into the extracted folder
cd salary-intelligence-platform
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run the full pipeline once, in order:
```bash
python src/etl/01_ingest_raw.py
python src/etl/02_clean_and_reconcile.py
python src/etl/03_build_dimensions.py

createdb salary_dw
cp .env.example .env             # edit with your Postgres password
export $(cat .env | xargs)       # Windows: set vars manually or use python-dotenv
python src/etl/04_load_warehouse_postgres.py

python src/etl/05_feature_engineering.py

python ml/01_train_salary_regression.py
python ml/02_salary_classification.py
python ml/03_role_and_skill_recommendation.py "Data Scientist" "IN" "Senior"
```

Optional (adds real XGBoost/LightGBM/SHAP to the ML comparison):
```bash
pip install xgboost lightgbm shap
python ml/01_train_salary_regression.py   # re-run -- picks them up automatically
```

## 2. GitHub

```bash
git init
git add .
git commit -m "Initial commit: Salary Intelligence Platform"
git branch -M main
git remote add origin https://github.com/Mdimam0786/salary-intelligence-platform.git
git push -u origin main
```

**Before pushing**, make sure `.env` is NOT committed (it's already in
`.gitignore`) - it contains your local Postgres password.

**Repo polish checklist** (per the project brief's "professional GitHub"
requirement):
- [ ] Add 2-3 screenshots of your built Power BI pages to a `screenshots/`
      folder, referenced in the root `README.md`
- [ ] Record a short GIF of the Streamlit app (Phase 9) in action
- [ ] Add a `LICENSE` file (MIT is the common default for portfolio projects)
- [ ] Pin dependency versions in `requirements.txt` once your environment is
      final (`pip freeze > requirements.txt` after everything works)
- [ ] Add topic tags on GitHub: `data-engineering`, `machine-learning`,
      `power-bi`, `postgresql`, `streamlit`

## 3. Streamlit deployment (public demo)

The Streamlit app itself is built in Phase 9. Once it exists:

1. Push the repo to GitHub (step 2 above) - Streamlit Community Cloud
   deploys directly from a GitHub repo.
2. Go to https://share.streamlit.io → **New app** → select your repo,
   branch `main`, and the app file path (`streamlit_app/app.py`).
3. Under **Advanced settings**, add any secrets the app needs (e.g. if it
   reads from Postgres directly rather than a bundled model file - for a
   public demo, bundling the trained `.joblib` model files directly in the
   repo is simpler and avoids needing a public database connection at all).
4. Deploy. You'll get a public URL like
   `https://<app-name>.streamlit.app` - this is what goes on your resume
   and GitHub README.

**Resource limits to know**: Streamlit Community Cloud's free tier has
limited memory (1GB) - if the app loads the full `feature_store.csv`
(71K rows) into memory alongside a few `.joblib` models, that should fit
comfortably, but avoid also loading the raw 77K-row CSVs unnecessarily in
the deployed app.

## 4. What's NOT automated here, and why

I haven't wired up git/GitHub push or a live deploy step, so pushing a
commit, opening a PR, or deploying to Streamlit Community Cloud is a manual
step - every command above is meant to be copy-pasted and run yourself,
not something already done for you.

---

**Md Imamuddin** · [GitHub](https://github.com/Mdimam0786) · [LinkedIn](https://www.linkedin.com/in/md-imamuddin-5457391a9/) · mdimamuddinf786@gmail.com
