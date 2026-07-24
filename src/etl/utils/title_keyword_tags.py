"""
title_keyword_tags.py

Extracts technology/methodology KEYWORD TAGS from the raw job title text.

IMPORTANT LIMITATION (also documented in docs/feature_dictionary.md and the
Phase 3 SQL README): the source data has no discrete "skills" column. These
tags are a lightweight proxy mined from job TITLES only (e.g., a title
containing "Cloud" gets tagged `has_cloud=1`) -- they are NOT a substitute
for a true skills taxonomy and will under-count skills not mentioned in the
title. This is stated plainly rather than calling the output "skills."
"""

import re

TAG_PATTERNS = {
    "has_ml":        r"machine learning|\bml\b",
    "has_ai":        r"\bai\b|artificial intelligence",
    "has_cloud":     r"cloud|aws|azure|gcp",
    "has_bigdata":   r"big data|spark|hadoop",
    "has_bi":        r"\bbi\b|business intelligence|power ?bi|tableau",
    "has_nlp_cv":    r"nlp|computer vision|\bcv\b(?!\w)",
    "has_leadership": r"lead|manager|director|head of|vp\b|chief",
    "has_architecture": r"architect",
    "has_analytics": r"analytics|analyst",
    "has_engineering": r"engineer",
}


def extract_tags(title: str) -> dict:
    if not isinstance(title, str):
        title = ""
    t = title.lower()
    return {tag: int(bool(re.search(pattern, t))) for tag, pattern in TAG_PATTERNS.items()}
