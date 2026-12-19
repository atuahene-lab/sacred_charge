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
