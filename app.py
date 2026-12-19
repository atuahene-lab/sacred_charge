"""
================================================================================
PROJECT OVERVIEW: Ghana Church & Parachurch Spatial Distribution Map
================================================================================
What this file does (app.py):
    1. Loads live Ghana church & parachurch locations from OpenStreetMap
       (via src/data_loader.py) — no static CSV needed.
    2. Loads permanently registered locations from Google Sheets (if connected).
    3. Displays an interactive map of Ghana with hover tooltips, KPI cards,
       region/category/denomination filters, and a density heatmap toggle.
    4. Provides an online Registration Portal where churches & parachurches can
       submit their details and save them permanently to Google Sheets.
================================================================================
"""

# ==============================================================================
# >>> START OF STEP 4: INTERACTIVE STREAMLIT MAP & FILTERS (app.py) <<<
# ==============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px

# Google Sheets connector for permanent saving
from streamlit_gsheets import GSheetsConnection

# Cached live OpenStreetMap fetcher from src/data_loader.py
from src.data_loader import load_live_church_data


# ------------------------------------------------------------------------------
# 4A. PAGE CONFIGURATION & TITLE
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="Sacred Charge | Ghana Church & Parachurch Map",
    page_icon="⛪",
    layout="wide",
)

st.title("Sacred Charge: Ghana Church & Parachurch Spatial Map")
st.caption(
    "Explore the geographical distribution of Christian churches and parachurch "
    "organizations across Ghana to support evangelism, church planting, and growth."
)


# ------------------------------------------------------------------------------
# 4B. GOOGLE SHEETS HELPER FUNCTIONS (PERMANENT STORAGE)
# ------------------------------------------------------------------------------
# These two functions connect to a Google Sheet using Streamlit Secrets.
# If Secrets aren't configured yet, the app safely falls back to session memory.

SCHEMA_COLUMNS = [
    "name", "category", "denomination_or_focus", "region",
    "district", "latitude", "longitude", "status", "contact",
]

def load_registered_from_gsheets():
    """Reads all permanently registered churches from Google Sheets."""
    try:
        conn = st.connection("gsheets", type=GSheetsConnection)
        sheet_df = conn.read(ttl=60)  # Refresh from sheet every 60 seconds
        if sheet_df is None or sheet_df.empty:
            return pd.DataFrame(columns=SCHEMA_COLUMNS), True
        # Keep only our expected schema columns
        for col in SCHEMA_COLUMNS:
            if col not in sheet_df.columns:
                sheet_df[col] = "N/A"
        sheet_df = sheet_df[SCHEMA_COLUMNS].dropna(subset=["latitude", "longitude"])
        return sheet_df, True
    except Exception:
        return pd.DataFrame(columns=SCHEMA_COLUMNS), False


def save_record_to_gsheets(new_record):
    """Appends one new church/parachurch registration to Google Sheets."""
    try:
        conn = st.connection("gsheets", type=GSheetsConnection)
        existing_df = conn.read(ttl=0)
        new_row_df = pd.DataFrame([new_record], columns=SCHEMA_COLUMNS)

        if existing_df is None or existing_df.empty:
            updated_df = new_row_df
        else:
            existing_df = existing_df[SCHEMA_COLUMNS]
            updated_df = pd.concat([existing_df, new_row_df], ignore_index=True)

        conn.update(data=updated_df)
        return True, "Saved permanently to Google Sheets!"
    except Exception as e:
        return False, f"Google Sheets not configured yet ({e}). Saved to current session only."


# ------------------------------------------------------------------------------
# 4C. LOAD & MERGE ALL DATA (OPENSTREETMAP + GOOGLE SHEETS + SESSION)
# ------------------------------------------------------------------------------
# 1. Live OpenStreetMap data
df, source_message = load_live_church_data()

# 2. Permanently registered entries from Google Sheets
gsheets_df, gsheets_connected = load_registered_from_gsheets()
if not gsheets_df.empty:
    df = pd.concat([df, gsheets_df], ignore_index=True)

# 3. Any entries submitted during the current browser session (fallback)
if st.session_state.get("submitted_locations"):
    df = pd.concat(
        [df, pd.DataFrame(st.session_state["submitted_locations"])],
        ignore_index=True,
    )

# Show a concise status banner
if gsheets_connected:
    st.info(f"{source_message} | Google Sheets connected ({len(gsheets_df)} registered entries).")
else:
    st.info(f"{source_message} | Google Sheets not connected yet (session mode active).")


# ------------------------------------------------------------------------------
# 4D. SIDEBAR FILTERS & CONTROLS
# ------------------------------------------------------------------------------
st.sidebar.header("Filter Locations")

search_query = st.sidebar.text_input(
    "Search by Name",
    placeholder="e.g., Pentecost, Methodist, SU...",
)

all_categories = sorted(df["category"].astype(str).unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Category",
    options=all_categories,
    default=all_categories,
)

all_regions = sorted(df["region"].astype(str).unique().tolist())
selected_regions = st.sidebar.multiselect(
    "Region",
    options=all_regions,
    default=[],
    placeholder="All Regions (select to filter)",
)

all_denoms = sorted(df["denomination_or_focus"].astype(str).unique().tolist())
selected_denoms = st.sidebar.multiselect(
    "Denomination / Focus",
    options=all_denoms,
    default=[],
    placeholder="All Denominations / Focuses",
)

map_mode = st.sidebar.radio(
    "Map View Mode",
    options=["Pin Map (Hover for Details)", "Density Heatmap"],
)


# ------------------------------------------------------------------------------
# 4E. APPLY THE FILTERS TO OUR TABLE
# ------------------------------------------------------------------------------
filtered_df = df.copy()

if search_query:
    filtered_df = filtered_df[
        filtered_df["name"].astype(str).str.contains(search_query, case=False, na=False)
    ]

if selected_categories:
    filtered_df = filtered_df[filtered_df["category"].isin(selected_categories)]

if selected_regions:
    filtered_df = filtered_df[filtered_df["region"].isin(selected_regions)]

if selected_denoms:
    filtered_df = filtered_df[
        filtered_df["denomination_or_focus"].isin(selected_denoms)
    ]


# ------------------------------------------------------------------------------
# 4F. DISPLAY SUMMARY KPI METRICS
# ------------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

total_count = len(filtered_df)
church_count = (filtered_df["category"] == "Church").sum()
parachurch_count = (filtered_df["category"] == "Parachurch").sum()
region_count = filtered_df[filtered_df["region"] != "N/A"]["region"].nunique()

col1.metric("Total Mapped", f"{total_count:,}")
col2.metric("Churches", f"{church_count:,}")
col3.metric("Parachurches", f"{parachurch_count:,}")
col4.metric("Named Regions", f"{region_count}")


# ------------------------------------------------------------------------------
# 4G. BUILD THE INTERACTIVE GHANA MAP
# ------------------------------------------------------------------------------
GHANA_CENTER = {"lat": 7.9465, "lon": -1.0232}

if filtered_df.empty:
    st.warning("No locations match your current filters. Try clearing a filter.")
else:
    if map_mode == "Pin Map (Hover for Details)":
        fig = px.scatter_map(
            filtered_df,
            lat="latitude",
            lon="longitude",
            color="category",
            hover_name="name",
            hover_data={
                "category": True,
                "denomination_or_focus": True,
                "region": True,
                "district": True,
                "status": True,
                "contact": True,
                "latitude": ":.4f",
                "longitude": ":.4f",
            },
            color_discrete_map={
                "Church": "#1f77b4",       # Blue pins for churches
                "Parachurch": "#f5a623",   # Gold pins for parachurches
            },
            zoom=5.7,
            center=GHANA_CENTER,
            height=620,
        )
        fig.update_traces(marker=dict(size=9, opacity=0.85))
    else:
        fig = px.density_map(
            filtered_df,
            lat="latitude",
            lon="longitude",
            radius=18,
            zoom=5.7,
            center=GHANA_CENTER,
            height=620,
            hover_name="name",
            hover_data={"region": True, "category": True},
        )

    fig.update_layout(
        map_style="open-street-map",
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        legend_title_text="Category",
    )

    st.plotly_chart(fig, use_container_width=True)


# ------------------------------------------------------------------------------
# 4H. EXPANDABLE DATA TABLE FOR INSPECTION
# ------------------------------------------------------------------------------
with st.expander("View Filtered Locations Table"):
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

# ==============================================================================
# >>> END OF STEP 4: INTERACTIVE STREAMLIT MAP & FILTERS (app.py) <<<
# ==============================================================================


# ==============================================================================
# >>> START OF STEP 5: CHURCH & PARACHURCH REGISTRATION PORTAL <<<
# ==============================================================================
if "submitted_locations" not in st.session_state:
    st.session_state["submitted_locations"] = []

GHANA_REGIONS = [
    "Ahafo", "Ashanti", "Bono", "Bono East", "Central", "Eastern",
    "Greater Accra", "North East", "Northern", "Oti", "Savannah",
    "Upper East", "Upper West", "Volta", "Western", "Western North",
]

st.divider()
st.subheader("Register a Church or Parachurch Location")
st.caption(
    "Know a church plant, congregation, or parachurch ministry missing from the map? "
    "Submit its details below to add it permanently."
)

with st.expander("Open Registration Form", expanded=False):
    with st.form("church_registration_form", clear_on_submit=True):
        col_a, col_b = st.columns(2)

        with col_a:
            reg_name = st.text_input(
                "Church or Parachurch Name *",
                placeholder="e.g., Grace Chapel International - Tamale",
            )
            reg_category = st.selectbox("Category *", options=["Church", "Parachurch"])
            reg_denom = st.text_input(
                "Denomination / Ministry Focus",
                placeholder="e.g., Pentecostal, Campus Ministry, Medical Mission",
            )
            reg_status = st.selectbox(
                "Status *",
                options=["Active", "Church Plant", "Needs Support"],
            )

        with col_b:
            reg_region = st.selectbox("Region *", options=GHANA_REGIONS)
            reg_district = st.text_input(
                "District / MMDA",
                placeholder="e.g., Accra Metropolitan, Tamale Metro",
            )
            reg_lat = st.number_input(
                "Latitude (Decimal Degrees) *",
                min_value=4.7000,
                max_value=11.2000,
                value=5.6037,
                format="%.4f",
            )
            reg_lon = st.number_input(
                "Longitude (Decimal Degrees) *",
                min_value=-3.3000,
                max_value=1.3000,
                value=-0.1870,
                format="%.4f",
            )

        reg_contact = st.text_input(
            "Contact Info (Phone, Email, or Website)",
            placeholder="e.g., +233 XX XXX XXXX or https://example.org",
        )

        submitted = st.form_submit_button("Submit Location to Map")

        if submitted:
            if not reg_name.strip():
                st.error("Please enter the Church or Parachurch Name before submitting.")
            else:
                new_record = {
                    "name": reg_name.strip(),
                    "category": reg_category,
                    "denomination_or_focus": reg_denom.strip() or "N/A",
                    "region": reg_region,
                    "district": reg_district.strip() or "N/A",
                    "latitude": float(reg_lat),
                    "longitude": float(reg_lon),
                    "status": reg_status,
                    "contact": reg_contact.strip() or "N/A",
                }

                # Try saving permanently to Google Sheets first
                saved, msg = save_record_to_gsheets(new_record)
                if saved:
                    st.success(f"Registered **{new_record['name']}**! {msg}")
                    st.rerun()
                else:
                    # Fallback to session memory if Google Sheets isn't connected yet
                    st.session_state["submitted_locations"].append(new_record)
                    st.warning(f"Registered **{new_record['name']}** in current session. {msg}")

# Display session fallback entries with CSV export if Google Sheets isn't linked
if st.session_state["submitted_locations"]:
    st.markdown(f"**Session Registrations ({len(st.session_state['submitted_locations'])})**")
    submitted_df = pd.DataFrame(st.session_state["submitted_locations"])
    st.dataframe(submitted_df, use_container_width=True, hide_index=True)

    st.download_button(
        label="Download New Registrations (CSV)",
        data=submitted_df.to_csv(index=False).encode("utf-8"),
        file_name="new_ghana_church_registrations.csv",
        mime="text/csv",
    )

# ==============================================================================
# >>> END OF STEP 5: CHURCH & PARACHURCH REGISTRATION PORTAL <<<
# ==============================================================================
