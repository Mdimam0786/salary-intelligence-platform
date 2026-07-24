"""
region_map.py
Maps ISO-ish country codes to a business-friendly region grouping used in
dim_geography. Kept as a standalone module so it can be extended when new
countries appear in future data sources (per the "extensible without
architecture changes" requirement in the project brief).
"""

REGION_MAP = {
    # North America
    "US": "North America", "CA": "North America", "MX": "North America",
    # India (broken out on purpose -- this project has a dedicated India focus)
    "IN": "India",
    # Europe
    "GB": "Europe", "DE": "Europe", "FR": "Europe", "ES": "Europe", "NL": "Europe",
    "IE": "Europe", "PT": "Europe", "IT": "Europe", "PL": "Europe", "LT": "Europe",
    "LV": "Europe", "EE": "Europe", "CH": "Europe", "AT": "Europe", "BE": "Europe",
    "SE": "Europe", "NO": "Europe", "DK": "Europe", "FI": "Europe", "GR": "Europe",
    "RO": "Europe", "HU": "Europe", "CZ": "Europe", "SK": "Europe", "BG": "Europe",
    "HR": "Europe", "SI": "Europe", "UA": "Europe", "RS": "Europe", "LU": "Europe",
    # APAC
    "AU": "APAC", "NZ": "APAC", "SG": "APAC", "JP": "APAC", "CN": "APAC",
    "HK": "APAC", "KR": "APAC", "TH": "APAC", "MY": "APAC", "PH": "APAC",
    "ID": "APAC", "VN": "APAC", "TW": "APAC", "PK": "APAC", "BD": "APAC",
    # Middle East
    "AE": "Middle East", "SA": "Middle East", "IL": "Middle East", "TR": "Middle East",
    "QA": "Middle East", "KW": "Middle East",
    # LATAM
    "BR": "LATAM", "AR": "LATAM", "CL": "LATAM", "CO": "LATAM", "PE": "LATAM",
    # Africa
    "ZA": "Africa", "NG": "Africa", "EG": "Africa", "KE": "Africa",
}


def get_region(country_code: str) -> str:
    if not isinstance(country_code, str):
        return "Other"
    return REGION_MAP.get(country_code.strip().upper(), "Other")
