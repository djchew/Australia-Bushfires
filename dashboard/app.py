"""Main Streamlit dashboard app"""

import streamlit as st
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

st.set_page_config(
    page_title="Australia Bushfire & Air Quality Dashboard",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🔥 Australia Bushfire & Air Quality Dashboard")

st.markdown("""
## Welcome to the Bushfire & Air Quality Dashboard

This dashboard visualizes Australian bushfire activity from 2019-2023 and its impact
on air quality across major cities.

### 📊 Dashboard Pages

1. **Fire Map** - Interactive map showing hotspot locations, fire polygons, and city air quality
2. **Air Quality** - Detailed PM2.5 analysis and trends across cities
3. **Seasonal Patterns** - Heatmaps and correlations between fire activity and air pollution
4. **Risk Forecast** - Composite risk scoring and trend analysis

### 📡 Data Sources

- **NASA FIRMS**: Satellite-detected hotspots (MODIS & VIIRS)
- **Geoscience Australia**: Confirmed fire boundaries and extents
- **WAQI**: Historical and real-time air quality measurements

### 🔄 Data Updates

Data is automatically refreshed daily at 06:00 AM AEDT with:
- Previous day's DEA hotspot detections
- Latest city air quality readings
- Updated risk assessments

### 💡 Key Insights

- **Seasonal patterns**: Australian bushfire season peaks in summer (December-February)
- **Regional impacts**: Smoke from fires significantly impacts downwind cities
- **Risk correlation**: High fire intensity (FRP) correlates with air quality degradation
- **Health impacts**: PM2.5 during fire seasons often exceeds health guidelines

### ℹ️ How to Use

Use the **sidebar filters** to:
- Select a date range
- Filter by state or city
- Toggle map layers
- Customize visualization settings

---

**Last Updated**: Daily at 06:00 AM AEDT

**Questions or Feedback?** Contact: bushfire-dashboard@example.com
""")

st.info("""
🚀 **Tip**: Navigate to the pages using the sidebar menu on the left.
Start with the Fire Map for an overview, then explore detailed analyses in other pages.
""")

with st.expander("📖 About This Project"):
    st.markdown("""
    ### Project Overview

    This dashboard was built to provide integrated analysis of Australian bushfire activity
    and its health impacts through air quality degradation.

    ### Methodology

    - **Hotspot Detection**: Uses NASA FIRMS satellite data (3-hour latency) and DEA WFS
      real-time hotspots (10-minute updates)
    - **Fire Polygons**: Aggregates confirmed fire boundaries from all Australian states
    - **Air Quality**: Combines automated monitoring stations with WAQI historical data
    - **Risk Scoring**: Composite metric combining FRP intensity, fire count, and PM2.5

    ### Data Accuracy Notes

    - Satellite hotspots detect thermal anomalies; not all are fires
    - Air quality data may have gaps; interpolated for visualization
    - Risk scores are formula-based; actual conditions may vary by location
    - Historic data (2019-2023) is complete; current data updated daily

    ### Technology Stack

    - **Python**: Data processing & pipelines
    - **Streamlit**: Interactive dashboard
    - **Folium/Plotly**: Interactive visualizations
    - **GeoPandas**: Spatial analysis
    - **Parquet**: Efficient data storage

    """)
