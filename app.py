"""
================================================================================
PROJECT OVERVIEW: Ghana Church & Parachurch Spatial Distribution Map
================================================================================
What we are building:
    An interactive web map of Ghana using Python and Streamlit. Evangelists,
    church planters, and ministry leaders will be able to hover their cursor
    over any church or parachurch pin on the map to view its details (name,
    denomination, region, status, and contact info) and filter locations to
    spot areas that need new church plants or support.

How it works (Big Picture):
    Step 1: Define the Data Schema (structure the table of information)
    Step 2: Gather & Clean GIS Data (pull coordinates from maps/registries)
    Step 3: Build the Interactive Map & Filters (display pins with hover cards)
    Step 4: Deploy to Streamlit Community Cloud (share the live web app)
================================================================================
"""

# ==============================================================================
# >>> START OF STEP 1: DEFINE THE DATA SCHEMA <<<
# ==============================================================================

# We import 'pandas' to organize our church data into a neat table (DataFrame),
# similar to an Excel spreadsheet inside Python.
import pandas as pd


# ------------------------------------------------------------------------------
# 1A. DEFINE THE REQUIRED COLUMNS (THE SCHEMA)
# ------------------------------------------------------------------------------
# This list acts as our "blueprint". Every church or parachurch we add—whether
# typed manually, uploaded from a CSV, or pulled from OpenStreetMap—must have
# these exact column names so the map and hover tooltips work smoothly.

SCHEMA_COLUMNS = [
    "name",                    # Official name of the church or parachurch
    "category",                # Either "Church" or "Parachurch"
    "denomination_or_focus",   # e.g., Pentecostal, Presbyterian, Campus Ministry
    "region",                  # One of Ghana's 16 administrative regions
    "district",                # Metropolitan, Municipal, or District Assembly (MMDA)
    "latitude",                # North-South map coordinate (decimal degrees)
    "longitude",               # East-West map coordinate (decimal degrees)
    "status",                  # e.g., "Active", "Church Plant", or "Needs Support"
    "contact",                 # Phone, email, or website ("N/A" if not available)
]


# ------------------------------------------------------------------------------
# 1B. DEFINE ALLOWED VALUES FOR CLEAN FILTERING
# ------------------------------------------------------------------------------
# Keeping categories and statuses consistent ensures our sidebar dropdown
# filters won't break because of typos (like "church" vs "Church").

ALLOWED_CATEGORIES = ["Church", "Parachurch"]

ALLOWED_STATUSES = ["Active", "Church Plant", "Needs Support"]


# ------------------------------------------------------------------------------
# 1C. CREATE A STARTER DATASET (REAL GHANA EXAMPLES)
# ------------------------------------------------------------------------------
# Here we create a small sample list of real churches and parachurches in Ghana
# to test our schema. Where a specific detail (like a direct contact) is not
# available, we explicitly fill it with "N/A".

starter_data = [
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
# 1D. BUILD & VALIDATE THE DATAFRAME
# ------------------------------------------------------------------------------
# This function turns our list of dictionaries into a clean pandas table,
# fills any missing values with "N/A", and checks that coordinates are numbers.

def create_church_dataframe(records):
    """
    Takes a list of church/parachurch records, applies the standard schema,
    and returns a clean pandas DataFrame ready for mapping.
    """
    # Convert the raw list into a structured table using our blueprint columns
    df = pd.DataFrame(records, columns=SCHEMA_COLUMNS)

    # Replace any missing text values with "N/A" so tooltips always look neat
    text_columns = [
        "name",
        "category",
        "denomination_or_focus",
        "region",
        "district",
        "status",
        "contact",
    ]
    for col in text_columns:
        df[col] = df[col].fillna("N/A")

    # Ensure latitude and longitude are stored as decimal numbers (floats)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

    return df


# ------------------------------------------------------------------------------
# 1E. QUICK TEST (ACHIEVED RESULT)
# ------------------------------------------------------------------------------
# Running this file directly will print the structured table so we can verify
# that all columns, coordinates, and "N/A" fallbacks look right before Step 2.

if __name__ == "__main__":
    df_churches = create_church_dataframe(starter_data)
    print("Step 1 complete! Schema created with", len(df_churches), "starter records:\n")
    print(df_churches.to_string(index=False))

# ==============================================================================
# >>> END OF STEP 1: DEFINE THE DATA SCHEMA <<<
# ==============================================================================



# ==============================================================================
# >>> START OF STEP 2: GATHER & CLEAN THE GIS DATA <<<
# ==============================================================================

# We import 'requests' to fetch live map data from the internet (OpenStreetMap),
# 'os' to check/create folders on your computer or Streamlit server, and
# 'json' to handle geographic boundary files (GeoJSON).
import os
import json
import requests
import pandas as pd


# ------------------------------------------------------------------------------
# 2A. DEFINE WHERE TO SAVE CLEANED DATA
# ------------------------------------------------------------------------------
# Saving the cleaned data locally as a CSV avoids hammering OpenStreetMap every
# time someone opens your Streamlit web app. It makes the app load much faster!

DATA_DIR = "data"
OUTPUT_CSV = os.path.join(DATA_DIR, "ghana_churches_clean.csv")

# Create the 'data' folder automatically if it doesn't exist yet
os.makedirs(DATA_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# 2B. PULL CHURCH & PARACHURCH DATA FROM OPENSTREETMAP (OVERPASS API)
# ------------------------------------------------------------------------------
# Overpass API is a free service that lets us query OpenStreetMap.
# Below is Ghana's approximate bounding box: (South, West, North, East).
# We ask for:
#   1. All Christian places of worship (Churches)
#   2. All offices tagged as 'religion' or 'christian' (Parachurches/HQs)

def fetch_ghana_osm_data():
    """
    Queries the OpenStreetMap Overpass API for Christian churches and
    religious/parachurch offices inside Ghana's bounding box.
    Returns a list of raw dictionary records.
    """
    overpass_url = "https://overpass-api.de/api/interpreter"

    # Ghana bounding box: lat 4.73 to 11.17, lon -3.26 to 1.20
    overpass_query = """
    [out:json][timeout:60];
    (
      // 1. Mapped Christian Churches (points, buildings, and land areas)
      node["amenity"="place_of_worship"]["religion"="christian"](4.73,-3.26,11.17,1.20);
      way["amenity"="place_of_worship"]["religion"="christian"](4.73,-3.26,11.17,1.20);
      relation["amenity"="place_of_worship"]["religion"="christian"](4.73,-3.26,11.17,1.20);

      // 2. Religious & Parachurch Offices / Organizations
      node["office"="religion"](4.73,-3.26,11.17,1.20);
      way["office"="religion"](4.73,-3.26,11.17,1.20);
    );
    out center;
    """

    print("Fetching church and parachurch locations from OpenStreetMap...")
    response = requests.post(overpass_url, data={"data": overpass_query}, timeout=90)
    response.raise_for_status()  # Stop and show an error if the request failed

    elements = response.json().get("elements", [])
    print(f"Downloaded {len(elements)} raw map items from OpenStreetMap.")
    return elements


# ------------------------------------------------------------------------------
# 2C. MAP RAW OPENSTREETMAP TAGS TO OUR STEP 1 SCHEMA
# ------------------------------------------------------------------------------
# OpenStreetMap stores details inside a 'tags' dictionary. This function
# translates those messy tags into our exact 9 columns from Step 1.
# Whenever a detail is missing online, we explicitly put "N/A".

def parse_osm_elements(elements):
    """
    Converts raw OpenStreetMap elements into clean records matching
    SCHEMA_COLUMNS from Step 1.
    """
    records = []

    for item in elements:
        tags = item.get("tags", {})

        # Get latitude and longitude:
        # 'node' items have lat/lon directly; 'way'/'relation' items use 'center'
        if "lat" in item and "lon" in item:
            lat = item["lat"]
            lon = item["lon"]
        elif "center" in item:
            lat = item["center"].get("lat")
            lon = item["center"].get("lon")
        else:
            lat, lon = None, None

        # Decide if it is a Church or a Parachurch/Office
        if tags.get("office") == "religion":
            category = "Parachurch"
        else:
            category = "Church"

        # Build a clean contact string from phone, website, or email if available
        contact_parts = []
        if tags.get("phone"):
            contact_parts.append(tags["phone"])
        if tags.get("website"):
            contact_parts.append(tags["website"])
        if tags.get("email"):
            contact_parts.append(tags["email"])
        contact = " | ".join(contact_parts) if contact_parts else "N/A"

        # Match every field to our Step 1 blueprint (SCHEMA_COLUMNS)
        records.append({
            "name": tags.get("name", "N/A"),
            "category": category,
            "denomination_or_focus": tags.get("denomination", "N/A").title(),
            "region": tags.get("addr:region", tags.get("addr:state", "N/A")),
            "district": tags.get("addr:district", tags.get("addr:city", "N/A")),
            "latitude": lat,
            "longitude": lon,
            "status": "Active",
            "contact": contact,
        })

    return records


# ------------------------------------------------------------------------------
# 2D. CLEAN, STANDARDIZE & DEDUPLICATE THE DATA
# ------------------------------------------------------------------------------
# Real-world map data is messy. This function:
#   1. Drops any rows missing valid latitude/longitude coordinates.
#   2. Standardizes region names (fixing extra spaces or old/short names).
#   3. Removes duplicate entries (same name at the exact same location).

def clean_church_data(df):
    """
    Cleans coordinates, standardizes Ghana region names, fills missing values
    with "N/A", and removes duplicate church/parachurch entries.
    """
    # 1. Drop rows that do not have valid map coordinates
    before_coords = len(df)
    df = df.dropna(subset=["latitude", "longitude"]).copy()
    print(f"Dropped {before_coords - len(df)} rows missing coordinates.")

    # 2. Keep only points strictly inside Ghana's rough bounding box
    df = df[
        (df["latitude"].between(4.7, 11.2)) &
        (df["longitude"].between(-3.3, 1.3))
    ]

    # 3. Standardize text formatting and fill empty values with "N/A"
    text_cols = [
        "name", "category", "denomination_or_focus",
        "region", "district", "status", "contact"
    ]
    for col in text_cols:
        df[col] = df[col].fillna("N/A").astype(str).str.strip()
        df[col] = df[col].replace({"": "N/A", "none": "N/A", "None": "N/A"})

    # Standardize common variations of Ghana region names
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

    # 4. Deduplicate: round coordinates slightly (~11 meters) to catch duplicates
    #    where the same church was mapped twice with slightly different clicks
    df["_lat_round"] = df["latitude"].round(4)
    df["_lon_round"] = df["longitude"].round(4)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["name", "_lat_round", "_lon_round"], keep="first")
    df = df.drop(columns=["_lat_round", "_lon_round"])
    print(f"Removed {before_dedup - len(df)} duplicate entries.")

    # Reset the row index so the table stays neatly numbered
    return df.reset_index(drop=True)


# ------------------------------------------------------------------------------
# 2E. OPTIONAL: LOAD GHANA REGIONAL/DISTRICT BOUNDARY GEOJSON
# ------------------------------------------------------------------------------
# To draw regional borders on the map and calculate church density per district,
# you can download Ghana's official boundary GeoJSON from Humanitarian Data
# Exchange (HDX) and save it in data/ghana_regions.geojson.

BOUNDARY_GEOJSON_PATH = os.path.join(DATA_DIR, "ghana_regions.geojson")

def load_ghana_boundaries(filepath=BOUNDARY_GEOJSON_PATH):
    """
    Loads Ghana regional/district boundary polygons from a local GeoJSON file
    if available. Returns None if the file hasn't been added yet.
    """
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    print(f"Note: Boundary file not found at '{filepath}'. Add it later for border overlays.")
    return None


# ------------------------------------------------------------------------------
# 2F. RUN STEP 2 PIPELINE (ACHIEVED RESULT)
# ------------------------------------------------------------------------------
# When run directly, this block:
#   1. Pulls real Ghana churches/parachurches from OpenStreetMap
#   2. Combines them with our Step 1 'starter_data'
#   3. Cleans, standardizes, and deduplicates the combined table
#   4. Saves the result to data/ghana_churches_clean.csv

def build_and_save_dataset():
    # Start with our verified Step 1 starter records
    all_records = list(starter_data)

    # Pull live OpenStreetMap records (if internet/API is reachable)
    try:
        raw_elements = fetch_ghana_osm_data()
        osm_records = parse_osm_elements(raw_elements)
        all_records.extend(osm_records)
    except Exception as e:
        print(f"Could not fetch live OSM data ({e}). Using starter data only.")

    # Apply Step 1 schema, then run Step 2 cleaning
    df_raw = create_church_dataframe(all_records)
    df_clean = clean_church_data(df_raw)

    # Save the clean dataset to CSV for fast loading in Streamlit
    df_clean.to_csv(OUTPUT_CSV, index=False)
    print(f"Step 2 complete! Saved {len(df_clean)} clean records to {OUTPUT_CSV}.")
    return df_clean


if __name__ == "__main__":
    df_final = build_and_save_dataset()
    print(df_final.head(10).to_string(index=False))

# ==============================================================================
# >>> END OF STEP 2: GATHER & CLEAN THE GIS DATA <<<
# ==============================================================================


