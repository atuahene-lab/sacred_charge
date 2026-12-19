# ==============================================================================
# >>> START OF STEP 3B: CACHED DATA LOADER (src/data_loader.py) <<<
# ==============================================================================
# Purpose:
#   This file handles loading our Ghana church and parachurch dataset into
#   Streamlit. Using '@st.cache_data' saves the data in memory so the map
#   does NOT re-download or re-read the file every time a user clicks a filter
#   or hovers over a pin.
# ==============================================================================

import os
import json
import pandas as pd
import streamlit as st

# File paths relative to the main sacred_charge folder
DATA_DIR = "data"
CLEAN_CSV_PATH = os.path.join(DATA_DIR, "ghana_churches_clean.csv")
BOUNDARY_GEOJSON_PATH = os.path.join(DATA_DIR, "ghana_regions.geojson")


# ------------------------------------------------------------------------------
# 3B-1. FALLBACK STARTER DATA
# ------------------------------------------------------------------------------
# If the cleaned CSV file hasn't been generated yet, we use this small set of
# real Ghana churches and parachurches so the Streamlit app still opens cleanly
# without crashing.

FALLBACK_DATA = [
    {
        "name": "The Church of Pentecost (Head Office)",
        "category": "Church",
        "denomination_or_focus": "Pentecostal",
        "region": "Greater Accra",
        "district": "La Dade-Kotopon Municipal",
        "latitude": 5.5731,
        "longitude": -0.1558,
        "status": "Active",
        "contact": "https://thecophq.org",
    },
    {
        "name": "Presbyterian Church of Ghana (General Assembly)",
        "category": "Church",
        "denomination_or_focus": "Presbyterian",
        "region": "Greater Accra",
        "district": "Accra Metropolitan",
        "latitude": 5.5472,
        "longitude": -0.1932,
        "status": "Active",
        "contact": "https://pcgonline.org",
    },
    {
        "name": "Scripture Union Ghana (National Headquarters)",
        "category": "Parachurch",
        "denomination_or_focus": "Youth & Bible Ministry",
        "region": "Greater Accra",
        "district": "Accra Metropolitan",
        "latitude": 5.5656,
        "longitude": -0.2054,
        "status": "Active",
        "contact": "https://sughana.org",
    },
    {
        "name": "Ghana Fellowship of Evangelical Students (GHAFES)",
        "category": "Parachurch",
        "denomination_or_focus": "Campus Ministry",
        "region": "Greater Accra",
        "district": "Accra Metropolitan",
        "latitude": 5.5812,
        "longitude": -0.2141,
        "status": "Active",
        "contact": "N/A",
    },
    {
        "name": "Wesley Methodist Cathedral",
        "category": "Church",
        "denomination_or_focus": "Methodist",
        "region": "Ashanti",
        "district": "Kumasi Metropolitan",
        "latitude": 6.6914,
        "longitude": -1.6221,
        "status": "Active",
        "contact": "N/A",
    },
]


# ------------------------------------------------------------------------------
# 3B-2. CACHED CSV LOADER
# ------------------------------------------------------------------------------
# '@st.cache_data' tells Streamlit: "Load this once and remember the result."
# It makes sidebar filtering instant for users.

@st.cache_data(ttl=3600)
def load_church_data(csv_path: str = CLEAN_CSV_PATH) -> pd.DataFrame:
    """
    Loads the cleaned Ghana churches CSV if it exists.
    Otherwise, returns the starter fallback dataset so the app always runs.
    """
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(FALLBACK_DATA)

    # Ensure missing text values show as "N/A" and coordinates are valid numbers
    text_cols = [
        "name", "category", "denomination_or_focus",
        "region", "district", "status", "contact"
    ]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].fillna("N/A").astype(str).str.strip()

    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df = df.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

    return df


# ------------------------------------------------------------------------------
# 3B-3. CACHED GEOJSON BOUNDARY LOADER
# ------------------------------------------------------------------------------
# Loads Ghana regional boundary borders from data/ghana_regions.geojson if you
# upload one later. Returns None safely if the file isn't there yet.

@st.cache_data(ttl=3600)
def load_region_boundaries(geojson_path: str = BOUNDARY_GEOJSON_PATH):
    """
    Loads Ghana regional boundary polygons from GeoJSON if available.
    """
    if os.path.exists(geojson_path):
        with open(geojson_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# ==============================================================================
# >>> END OF STEP 3B: CACHED DATA LOADER (src/data_loader.py) <<<
# ==============================================================================
