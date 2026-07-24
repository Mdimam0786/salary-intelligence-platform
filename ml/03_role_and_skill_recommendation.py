"""
03_role_and_skill_recommendation.py
ML LAYER - Job/Role Recommendation + Skill Recommendation

Deliberately NOT a black-box collaborative-filtering system (there's no
user-item interaction history in this dataset -- no clicks, no applications).
Instead, this is a transparent, explainable CONTENT-BASED recommender built
directly on the validated Phase 3/5 salary-premium statistics: given a
person's current role, country, and experience level, it recommends (a)
which OTHER role families tend to pay more for someone at their level, and
(b) which title-keyword skill tags carry the largest reliable salary
premium they don't already have.

This is a legitimate, production-reasonable design choice for this dataset
(explicitly stated, not a workaround) -- true collaborative filtering would
need behavioral data this project doesn't have.

Run:
    python ml/03_role_and_skill_recommendation.py "Data Analyst" "US" "Mid-level"
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.etl.utils.logger import get_logger

log = get_logger("recommendation_engine")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEATURE_STORE = PROJECT_ROOT / "data" / "features" / "feature_store.csv"
TAG_PREMIUMS = PROJECT_ROOT / "data" / "features" / "skill_tag_premiums.csv"


class SalaryRecommendationEngine:
    def __init__(self):
        self.df = pd.read_csv(FEATURE_STORE)
        self.df = self.df[~self.df["is_salary_outlier"]]
        self.tag_premiums = pd.read_csv(TAG_PREMIUMS)
        self.tag_cols = [c for c in self.df.columns if c.startswith("has_")]

    def recommend_roles(self, current_role: str, country: str, experience_level: str, top_n: int = 5):
        """Which role families pay more, for someone at this experience level
        in this country, than the person's current role -- with the
        observed sample size so the recommendation's confidence is visible.

        IMPORTANT: this compares NOMINAL salary_usd within a single country,
        so it is NOT distorted by cross-country cost-of-living differences
        (a good property for this use case -- it answers "should I switch
        roles" for someone staying in the same country). Verified during
        Phase 6 development: India-based medians are genuinely $15-30K
        (confirmed against a consistent, correct implied FX rate of ~86.5
        INR/USD in the source data, not a conversion bug) vs $130K+ globally
        -- a real market gap, not an error. Do NOT use this method to compare
        role uplift ACROSS countries; use `ppp_adjusted_salary_usd`
        (Phase 5) for that instead."""
        subset = self.df[(self.df.country == country) & (self.df.experience_level == experience_level)]
        if subset.empty:
            log.warning(f"No observations for country={country}, experience={experience_level} "
                        f"-- falling back to global (all countries) comparison at this experience level")
            subset = self.df[self.df.experience_level == experience_level]

        role_stats = subset.groupby("role_family")["salary_usd"].agg(["median", "count"]).reset_index()
        role_stats = role_stats.rename(columns={"median": "median_salary", "count": "n_observations"})
        current_median = role_stats.loc[role_stats.role_family == current_role, "median_salary"]
        current_median = current_median.iloc[0] if not current_median.empty else subset["salary_usd"].median()

        role_stats["salary_uplift_usd"] = role_stats["median_salary"] - current_median
        role_stats["salary_uplift_pct"] = 100.0 * role_stats["salary_uplift_usd"] / current_median
        role_stats = role_stats[role_stats.role_family != current_role]
        role_stats = role_stats[role_stats.n_observations >= 15]  # reliability floor
        return role_stats.sort_values("salary_uplift_pct", ascending=False).head(top_n)

    def recommend_skills(self, current_tags: dict, top_n: int = 5):
        """Which RELIABLE (n>=100) title-keyword tags not already present
        carry the highest salary premium. `current_tags` is a dict like
        {"has_ml": 1, "has_cloud": 0, ...}."""
        reliable = self.tag_premiums[self.tag_premiums["reliable_n_ge_100"]]
        missing = reliable[reliable["tag"].apply(lambda t: current_tags.get(t, 0) == 0)]
        missing = missing[missing["premium_pct"] > 0]
        return missing.sort_values("premium_pct", ascending=False).head(top_n)[
            ["tag", "premium_pct", "n_with_tag"]]


def main():
    role = sys.argv[1] if len(sys.argv) > 1 else "Data Analyst"
    country = sys.argv[2] if len(sys.argv) > 2 else "US"
    experience = sys.argv[3] if len(sys.argv) > 3 else "Mid-level"

    log.info(f"=== Recommendation for: {role}, {country}, {experience} ===")
    engine = SalaryRecommendationEngine()

    role_recs = engine.recommend_roles(role, country, experience)
    log.info(f"Top role transitions by salary uplift:\n{role_recs.to_string(index=False)}")

    example_tags = {"has_ml": 0, "has_ai": 0, "has_cloud": 0, "has_bigdata": 0, "has_bi": 0,
                     "has_nlp_cv": 0, "has_leadership": 0, "has_architecture": 0,
                     "has_analytics": 1, "has_engineering": 0}
    skill_recs = engine.recommend_skills(example_tags)
    log.info(f"Top skill-tag recommendations (assuming only 'analytics' currently on your title):\n"
              f"{skill_recs.to_string(index=False)}")

    role_recs.to_csv(PROJECT_ROOT / "ml" / "reports" / "example_role_recommendations.csv", index=False)
    skill_recs.to_csv(PROJECT_ROOT / "ml" / "reports" / "example_skill_recommendations.csv", index=False)


if __name__ == "__main__":
    main()
