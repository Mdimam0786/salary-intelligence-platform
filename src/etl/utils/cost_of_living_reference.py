"""
cost_of_living_reference.py

IMPORTANT / READ BEFORE USING IN ANY REAL DECISION:
This is an ILLUSTRATIVE, APPROXIMATE cost-of-living index (US = 100 baseline)
for demonstration purposes only. Values are rough, static placeholders based
on general public knowledge of relative cost of living, NOT sourced from a
licensed, current cost-of-living API (e.g., Numbeo, ECA International, Mercer).

Why this exists anyway: the project brief calls for a "Cost of Living Proxy"
feature, and real production systems commonly integrate a licensed
third-party COL index exactly at this point in the pipeline. This module is
built so that integration is a drop-in replacement: swap `COL_INDEX` for a
live API call and every downstream feature (`ppp_adjusted_salary`, the
market competitiveness index, etc.) keeps working unchanged.

For a resume/interview project, be upfront about this if asked: "the COL
proxy is a placeholder constant, documented as such, with the pipeline
already structured to swap in a licensed COL API without touching any
downstream feature code."
"""

# US=100 baseline. Approximate/illustrative only.
COL_INDEX = {
    "US": 100, "CH": 122, "SG": 96, "NO": 97, "IE": 88, "AU": 85, "DK": 96,
    "GB": 78, "DE": 72, "CA": 75, "NL": 78, "FR": 72, "SE": 76, "NZ": 78,
    "JP": 68, "AE": 68, "IL": 82, "AT": 74, "BE": 74, "FI": 78, "KR": 65,
    "IT": 65, "ES": 60, "PT": 54, "GR": 52, "PL": 45, "CZ": 48, "HU": 44,
    "RO": 40, "HR": 46, "TR": 34, "MX": 42, "BR": 38, "AR": 34, "CL": 44,
    "CO": 33, "ZA": 38, "EG": 26, "NG": 30, "KE": 32, "IN": 25, "PK": 22,
    "BD": 24, "PH": 33, "VN": 28, "ID": 32, "TH": 38, "MY": 38, "CN": 42,
    "HK": 90, "TW": 55,
}
DEFAULT_COL_INDEX = 55  # fallback for countries not in the table (documented, not hidden)


def get_col_index(country_code: str) -> tuple:
    """Returns (index_value, was_estimated_flag)."""
    if not isinstance(country_code, str):
        return DEFAULT_COL_INDEX, True
    code = country_code.strip().upper()
    if code in COL_INDEX:
        return COL_INDEX[code], False
    return DEFAULT_COL_INDEX, True
