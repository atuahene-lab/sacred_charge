"""
================================================================================
PROJECT OVERVIEW: Ghana Church & Parachurch Spatial Distribution Map
================================================================================
What this file does (app.py):
    This is the main Streamlit web application. It connects to our live web
    data loader (src/data_loader.py), adds interactive sidebar filters, shows
    summary numbers (KPIs), and plots every church and parachurch on a map of
    Ghana where hovering over any pin reveals its details.
================================================================================
"""

# ==============================================================================
# >>> START OF STEP 4: INTERACTIVE STREAMLIT MAP & FILTERS (app.py) <<<
# ==============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px

# Import our cached live OpenStreetMap fetcher from src/data_loader.py
from src.data_loader import load_live_church_data


# ------------------------------------------------------------------------------
# 4A. PAGE CONFIGURATION & TITLE
# ------------------------------------------------------------------------------
# 'layout="wide"' gives the Ghana map plenty of room on the screen.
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
# 4B. LOAD LIVE DATA (CACHED IN MEMORY — NO CSV NEEDED)
# ------------------------------------------------------------------------------
df, source_message = load_live_church_data()

# Show a small info banner telling users where the data came from
st.info(source_message)


# ------------------------------------------------------------------------------
# 4C. SIDEBAR FILTERS & CONTROLS
# ------------------------------------------------------------------------------
st.sidebar.header("Filter Locations")

# 1. Search by church or parachurch name
search_query = st.sidebar.text_input(
    "Search by Name",
    placeholder="e.g., Pentecost, Methodist, SU..."
)

# 2. Category filter (Church vs Parachurch)
all_categories = sorted(df["category"].unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Category",
    options=all_categories,
    default=all_categories,
)

# 3. Region filter
all_regions = sorted(df["region"].unique().tolist())
selected_regions = st.sidebar.multiselect(
    "Region",
    options=all_regions,
    default=[],
    placeholder="All Regions (select to filter)",
)

# 4. Denomination or Ministry Focus filter
all_denoms = sorted(df["denomination_or_focus"].unique().tolist())
selected_denoms = st.sidebar.multiselect(
    "Denomination / Focus",
    options=all_denoms,
    default=[],
    placeholder="All Denominations / Focuses",
)

# 5. Map Display Mode (Pins with hover cards vs Heatmap for unreached areas)
map_mode = st.sidebar.radio(
    "Map View Mode",
    options=["Pin Map (Hover for Details)", "Density Heatmap"],
)


# ------------------------------------------------------------------------------
# 4D. APPLY THE FILTERS TO OUR TABLE
# ------------------------------------------------------------------------------
filtered_df = df.copy()

if search_query:
    filtered_df = filtered_df[
        filtered_df["name"].str.contains(search_query, case=False, na=False)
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
# 4E. DISPLAY SUMMARY KPI METRICS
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
# 4F. BUILD THE INTERACTIVE GHANA MAP
# ------------------------------------------------------------------------------
# Center coordinates of Ghana so the map always opens framed on the country
GHANA_CENTER = {"lat": 7.9465, "lon": -1.0232}

if filtered_df.empty:
    st.warning("No locations match your current filters. Try clearing a filter.")
else:
    if map_mode == "Pin Map (Hover for Details)":
        # Scatter map with color-coded pins and instant hover tooltips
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
        # Density heatmap highlights heavily covered vs underserved areas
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

    # Use OpenStreetMap base tiles (free, no API key required)
    fig.update_layout(
        map_style="open-street-map",
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        legend_title_text="Category",
    )

    st.plotly_chart(fig, use_container_width=True)


# ------------------------------------------------------------------------------
# 4G. EXPANDABLE DATA TABLE FOR INSPECTION
# ------------------------------------------------------------------------------
with st.expander("View Filtered Locations Table"):
    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True,
    )

# ==============================================================================
# >>> END OF STEP 4: INTERACTIVE STREAMLIT MAP & FILTERS (app.py) <<<
# ==============================================================================



# ==============================================================================
# >>> START OF STEP 5: CHURCH & PARACHURCH REGISTRATION PORTAL <<<
# ==============================================================================
# What this section does:
#   Adds an online form inside the app where pastors, evangelists, or ministry
#   leaders can register a new church or parachurch location manually.
#   Submitted entries match our exact Step 1 schema (SCHEMA_COLUMNS) and are
#   stored in 'st.session_state' so they show up on the map right away.
#
# Note on permanent saving:
#   Streamlit Cloud does not keep local file edits forever. When you are ready
#   to save public submissions permanently, connect the submit button below to
#   a Google Sheet (using st-gsheets-connection) or a free Supabase database.
# ==============================================================================

# ------------------------------------------------------------------------------
# 5A. INITIALIZE IN-MEMORY STORAGE FOR NEW SUBMISSIONS
# ------------------------------------------------------------------------------
# 'st.session_state' remembers newly registered churches while the user is
# browsing the app without overwriting your scraped OpenStreetMap data.
if "submitted_locations" not in st.session_state:
    st.session_state["submitted_locations"] = []


# ------------------------------------------------------------------------------
# 5B. DEFINE GHANA'S 16 REGIONS FOR THE DROPDOWN
# ------------------------------------------------------------------------------
GHANA_REGIONS = [
    "Ahafo", "Ashanti", "Bono", "Bono East", "Central", "Eastern",
    "Greater Accra", "North East", "Northern", "Oti", "Savannah",
    "Upper East", "Upper West", "Volta", "Western", "Western North",
]


# ------------------------------------------------------------------------------
# 5C. BUILD THE REGISTRATION FORM UI
# ------------------------------------------------------------------------------
st.divider()
st.subheader("Register a Church or Parachurch Location")
st.caption(
    "Know a church plant, congregation, or parachurch ministry missing from the map? "
    "Submit its details below to include it."
)

# Putting the form inside an expander keeps the map view uncluttered
with st.expander("Open Registration Form", expanded=False):
    # 'st.form' groups all inputs so the page only reloads when Submit is clicked
    with st.form("church_registration_form", clear_on_submit=True):
        col_a, col_b = st.columns(2)

        with col_a:
            reg_name = st.text_input(
                "Church or Parachurch Name *",
                placeholder="e.g., Grace Chapel International - Tamale",
            )
            reg_category = st.selectbox(
                "Category *",
                options=["Church", "Parachurch"],
            )
            reg_denom = st.text_input(
                "Denomination / Ministry Focus",
                placeholder="e.g., Pentecostal, Campus Ministry, Medical Mission",
            )
            reg_status = st.selectbox(
                "Status *",
                options=["Active", "Church Plant", "Needs Support"],
            )

        with col_b:
            reg_region = st.selectbox(
                "Region *",
                options=GHANA_REGIONS,
            )
            reg_district = st.text_input(
                "District / MMDA",
                placeholder="e.g., Accra Metropolitan, Tamale Metro",
            )
            # Default values point to Accra; constrained to Ghana's rough borders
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

        # Submit button for the form
        submitted = st.form_submit_button("Submit Location to Map")

        if submitted:
            # Simple validation: require a name before saving
            if not reg_name.strip():
                st.error("Please enter the Church or Parachurch Name before submitting.")
            else:
                # Build the record using our exact Step 1 schema; default blanks to "N/A"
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
                st.session_state["submitted_locations"].append(new_record)
                st.success(f"Registered **{new_record['name']}** in {new_record['region']}!")


# ------------------------------------------------------------------------------
# 5D. DISPLAY NEWLY REGISTERED SUBMISSIONS (WITH EXPORT OPTION)
# ------------------------------------------------------------------------------
if st.session_state["submitted_locations"]:
    st.markdown(f"**Pending/Session Registrations ({len(st.session_state['submitted_locations'])})**")
    submitted_df = pd.DataFrame(st.session_state["submitted_locations"])
    st.dataframe(submitted_df, use_container_width=True, hide_index=True)

    # Allow an admin to download new submissions so nothing is lost
    st.download_button(
        label="Download New Registrations (CSV)",
        data=submitted_df.to_csv(index=False).encode("utf-8"),
        file_name="new_ghana_church_registrations.csv",
        mime="text/csv",
    )

# ==============================================================================
# >>> END OF STEP 5: CHURCH & PARACHURCH REGISTRATION PORTAL <<<
# ==============================================================================
