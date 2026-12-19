"""
================================================================================
PROJECT OVERVIEW: Ghana Church & Parachurch Spatial Distribution Map
================================================================================
What this file does (No CSV Required):
    Instead of reading from a local CSV file, this module pulls live church
    and parachurch location data directly from OpenStreetMap's Overpass API
    over the internet, cleans it in memory, and caches it for fast map use.

How it stays fast:
    '@st.cache_data(ttl=86400)' tells Streamlit to fetch the live web data
    once every 24 hours and keep it in memory so sidebar filters stay instant.
================================================================================
"""

# ==============================================================================
# >>> START OF LIVE WEB SCRAPER & DATA LOADER (src/data_loader.py) <<<
# ==============================================================================

import requests
import pandas as pd
import streamlit as st


# ------------------------------------------------------------------------------
# 1. DEFINE OUR STANDARD COLUMNS (SCHEMA)
# ------------------------------------------------------------------------------
SCHEMA_COLUMNS = [
    "name",
    "category",
    "denomination_or_focus",
    "region",
    "district",
    "latitude",
    "longitude",
    "status",
    "contact",
]

# Backup Overpass mirrors so if one server times out, others can answer
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]

# Identify our app politely as required by public OpenStreetMap services
HEADERS = {
    "User-Agent": "SacredChargeGhanaMap/1.0 (https://github.com/atuahene-lab/sacred_charge)",
}

# Split Ghana into South and North bands to reduce single-request timeouts
GHANA_BANDS = [
    (4.73, -3.26, 8.00, 1.20),
    (8.00, -3.26, 11.17, 1.20),
]


# ------------------------------------------------------------------------------
# 2. BACKUP STARTER RECORDS (IN-MEMORY ONLY)
# ------------------------------------------------------------------------------
# Used only if all Overpass servers fail or return no records.

BACKUP_RECORDS = [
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
# 3. FETCH LIVE DATA FROM OPENSTREETMAP (OVERPASS API)
# ------------------------------------------------------------------------------
def _query_overpass_band(bbox):
    """Queries Overpass mirrors for one South/North band of Ghana."""
    south, west, north, east = bbox
    query = f"""
    [out:json][timeout:45];
    (
      nwr["amenity"="place_of_worship"]["religion"="christian"]({south},{west},{north},{east});
      nwr["office"="religion"]({south},{west},{north},{east});
    );
    out center;
    """
    last_err = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            resp = requests.post(
                endpoint,
                data={"data": query},
                headers=HEADERS,
                timeout=60,
            )
            resp.raise_for_status()
            return resp.json().get("elements", [])
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"All Overpass endpoints failed for {bbox}: {last_err}")


def fetch_live_osm_ghana():
    """
    Pulls Christian places of worship and religious offices across Ghana
    in two bands so Overpass is less likely to time out.
    """
    elements = []
    errors = []
    for band in GHANA_BANDS:
        try:
            elements.extend(_query_overpass_band(band))
        except Exception as exc:
            errors.append(str(exc))

    # If both bands failed completely, raise so the caller knows why
    if not elements and errors:
        raise RuntimeError(" | ".join(errors))
    return elements


# ------------------------------------------------------------------------------
# 4. CONVERT RAW WEB DATA INTO OUR CLEAN SCHEMA
# ------------------------------------------------------------------------------
def parse_and_clean(elements):
    """
    Converts raw OpenStreetMap JSON items into a clean pandas DataFrame
    matching SCHEMA_COLUMNS, fills missing info with 'N/A', and removes
    duplicates.
    """
    records = list(BACKUP_RECORDS)

    for item in elements:
        tags = item.get("tags", {})

        # Nodes carry lat/lon directly; ways/relations use 'center'
        if "lat" in item and "lon" in item:
            lat, lon = item["lat"], item["lon"]
        elif "center" in item:
            lat, lon = item["center"].get("lat"), item["center"].get("lon")
        else:
            continue

        category = "Parachurch" if tags.get("office") == "religion" else "Church"

        contact_parts = [
            tags.get("phone"),
            tags.get("website"),
            tags.get("email"),
        ]
        contact_parts = [c for c in contact_parts if c]
        contact = " | ".join(contact_parts) if contact_parts else "N/A"

        records.append({
            "name": tags.get("name", "N/A"),
            "category": category,
            "denomination_or_focus": str(tags.get("denomination", "N/A")).title(),
            "region": tags.get("addr:region", tags.get("addr:state", "N/A")),
            "district": tags.get("addr:district", tags.get("addr:city", "N/A")),
            "latitude": lat,
            "longitude": lon,
            "status": "Active",
            "contact": contact,
        })

    df = pd.DataFrame(records, columns=SCHEMA_COLUMNS)

    text_cols = [
        "name", "category", "denomination_or_focus",
        "region", "district", "status", "contact"
    ]
    for col in text_cols:
        df[col] = df[col].fillna("N/A").astype(str).str.strip()
        df[col] = df[col].replace({"": "N/A", "None": "N/A", "none": "N/A"})

    # Keep only valid numeric coordinates inside Ghana
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df = df.dropna(subset=["latitude", "longitude"])
    df = df[
        (df["latitude"].between(4.7, 11.2)) &
        (df["longitude"].between(-3.3, 1.3))
    ]

    # Standardize common Ghana region name variations
    region_fixes = {
        "Greater Accra Region": "Greater Accra",
        "Ashanti Region": "Ashanti",
        "Western Region": "Western",
        "Western North Region": "Western North",
        "Central Region": "Central",
        "Eastern Region": "Eastern",
        "Volta Region": "Volta",
        "Oti Region": "Oti",
        "Northern Region": "Northern",
        "Savannah Region": "Savannah",
        "North East Region": "North East",
        "Upper East Region": "Upper East",
        "Upper West Region": "Upper West",
        "Bono Region": "Bono",
        "Bono East Region": "Bono East",
        "Ahafo Region": "Ahafo",
    }
    df["region"] = df["region"].replace(region_fixes)

    # Remove duplicate locations (~11m tolerance)
    df["_lat_r"] = df["latitude"].round(4)
    df["_lon_r"] = df["longitude"].round(4)
    df = df.drop_duplicates(subset=["name", "_lat_r", "_lon_r"], keep="first")
    df = df.drop(columns=["_lat_r", "_lon_r"]).reset_index(drop=True)

    return df


# ------------------------------------------------------------------------------
# 5. MAIN CACHED FUNCTION FOR APP.PY
# ------------------------------------------------------------------------------
@st.cache_data(ttl=86400, show_spinner="Fetching live Ghana church & parachurch locations...")
def load_live_church_data():
    """
    Returns (DataFrame, data_source_message).
    """
    try:
        elements = fetch_live_osm_ghana()
        df = parse_and_clean(elements)
        source_msg = f"Live data loaded from OpenStreetMap ({len(df):,} locations)."
        return df, source_msg
    except Exception as e:
        df = parse_and_clean([])
        source_msg = f"Live API unavailable ({e}). Showing {len(df)} backup records."
        return df, source_msg

# ==============================================================================
# >>> END OF LIVE WEB SCRAPER & DATA LOADER (src/data_loader.py) <<<
# ==============================================================================
