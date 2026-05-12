"""
CyberNova Solutions Ltd. — Simulated IIS Log Data Generator
Generates realistic IIS-style web server logs for the analytics prototype.
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

# ── Country definitions with Southern Africa weighted heavily ──────────────────
COUNTRIES = {
    "ZA": ("South Africa",    0.28),
    "BW": ("Botswana",        0.14),
    "ZW": ("Zimbabwe",        0.10),
    "ZM": ("Zambia",          0.08),
    "NA": ("Namibia",         0.07),
    "MZ": ("Mozambique",      0.05),
    "LS": ("Lesotho",         0.04),
    "SZ": ("Eswatini",        0.03),
    "MW": ("Malawi",          0.04),
    "TZ": ("Tanzania",        0.04),
    "KE": ("Kenya",           0.03),
    "NG": ("Nigeria",         0.03),
    "GB": ("United Kingdom",  0.02),
    "US": ("United States",   0.02),
    "IN": ("India",           0.01),
    "DE": ("Germany",         0.01),
    "AU": ("Australia",       0.01),
}
country_codes  = list(COUNTRIES.keys())
country_names  = [COUNTRIES[c][0] for c in country_codes]
country_weights = [COUNTRIES[c][1] for c in country_codes]

# ── URI / service definitions ─────────────────────────────────────────────────
URIS = {
    "/":                  ("Home",          0.20),
    "/schedule-demo":     ("Schedule Demo", 0.18),
    "/ai-assistant":      ("AI Assistant",  0.22),
    "/prototype":         ("Prototype",     0.12),
    "/events":            ("Events",        0.10),
    "/pricing":           ("Pricing",       0.08),
    "/about":             ("About",         0.05),
    "/contact":           ("Contact",       0.05),
}
uri_paths    = list(URIS.keys())
uri_labels   = [URIS[u][0] for u in uri_paths]
uri_weights  = [URIS[u][1] for u in uri_paths]

METHODS  = ["GET", "GET", "GET", "POST"]
STATUS_CODES = [200, 200, 200, 200, 200, 200, 301, 304, 400, 404, 500]
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X)",
    "Mozilla/5.0 (Linux; Android 11; Pixel 5)",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
]

def random_ip(country_code):
    """Return a fake IP loosely mapped to a region."""
    prefix_map = {
        "ZA": "41.0", "BW": "41.190", "ZW": "41.220",
        "ZM": "105.0", "NA": "196.0", "MZ": "41.220",
        "LS": "41.244", "SZ": "41.244", "MW": "41.70",
        "TZ": "41.72", "KE": "41.80", "NG": "105.112",
        "GB": "82.0", "US": "104.0", "IN": "49.0",
        "DE": "85.0", "AU": "1.136",
    }
    pfx = prefix_map.get(country_code, "10.0")
    return f"{pfx}.{random.randint(1,254)}.{random.randint(1,254)}"

def generate_logs(n=5000):
    rows = []
    start = datetime(2024, 9, 1)
    end   = datetime(2025, 3, 31)
    span  = int((end - start).total_seconds())

    for _ in range(n):
        ts      = start + timedelta(seconds=random.randint(0, span))
        country = random.choices(country_codes, weights=country_weights)[0]
        uri     = random.choices(uri_paths, weights=uri_weights)[0]
        method  = random.choices(METHODS)[0]
        status  = random.choices(STATUS_CODES, weights=[60,60,60,60,60,60,5,10,3,5,2])[0]
        bytes_  = random.randint(512, 102_400)
        timetaken = random.randint(10, 3000)

        rows.append({
            "date":        ts.strftime("%Y-%m-%d"),
            "time":        ts.strftime("%H:%M:%S"),
            "datetime":    ts,
            "c_ip":        random_ip(country),
            "cs_method":   method,
            "cs_uri_stem": uri,
            "service":     URIS[uri][0],
            "sc_status":   status,
            "sc_bytes":    bytes_,
            "time_taken":  timetaken,
            "country_code": country,
            "country":     COUNTRIES[country][0],
        })

    df = pd.DataFrame(rows).sort_values("datetime").reset_index(drop=True)
    return df

if __name__ == "__main__":
    df = generate_logs(5000)
    df.to_csv("data/cybernova_iis_logs.csv", index=False)
    print(f"Generated {len(df)} log records → data/cybernova_iis_logs.csv")
    print(df.head())
