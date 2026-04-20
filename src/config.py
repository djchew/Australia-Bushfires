from pathlib import Path
from dotenv import load_dotenv
import os
from typing import List, Dict

load_dotenv()

ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = ROOT_DIR / "data"
DATA_RAW = DATA_DIR / "raw"
DATA_PROCESSED = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "db"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"
SCRIPTS_DIR = ROOT_DIR / "scripts"

DATA_RAW.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "bushfire.db"

FIRMS_MAP_KEY = os.getenv("FIRMS_MAP_KEY", "")
WAQI_TOKEN = os.getenv("WAQI_TOKEN", "")
DEA_WFS_URL = os.getenv("DEA_WFS_URL", "https://hotspots.dea.ga.gov.au/geoserver/public/wfs")

STUDY_YEARS = list(range(2019, 2024))
PROXIMITY_RADIUS_KM = 200

CITIES = [
    {"id": "sydney", "name": "Sydney", "state": "NSW", "lat": -33.8688, "lon": 151.2093, "waqi_station": "sydney"},
    {"id": "melbourne", "name": "Melbourne", "state": "VIC", "lat": -37.8136, "lon": 144.9631, "waqi_station": "melbourne"},
    {"id": "canberra", "name": "Canberra", "state": "ACT", "lat": -35.2809, "lon": 149.1300, "waqi_station": "canberra"},
    {"id": "adelaide", "name": "Adelaide", "state": "SA", "lat": -34.9285, "lon": 138.6007, "waqi_station": "adelaide"},
    {"id": "brisbane", "name": "Brisbane", "state": "QLD", "lat": -27.4698, "lon": 153.0251, "waqi_station": "brisbane"},
    {"id": "perth", "name": "Perth", "state": "WA", "lat": -31.9505, "lon": 115.8605, "waqi_station": "perth"},
]

AUSTRALIA_BBOX = {
    "lat_min": -44,
    "lat_max": -10,
    "lon_min": 113,
    "lon_max": 154,
}

RISK_WEIGHTS = {
    "frp": 0.4,
    "pm25": 0.35,
    "fire_count": 0.25,
}

RISK_THRESHOLDS = {
    "low": 25,
    "moderate": 50,
    "high": 75,
    "extreme": 100,
}

FRP_PERCENTILE_BINS = [10, 25, 50, 75, 90]

AQI_BREAKPOINTS = [12, 35.4, 55.4, 150.4, 250.4, 500]
AQI_CATEGORIES = ["Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous"]

FIRE_SEVERITY_AREA_HA = {
    "low": (0, 500),
    "moderate": (500, 5000),
    "high": (5000, 50000),
    "extreme": (50000, float("inf")),
}

CRS_AUSTRALIA_ALBERS = "EPSG:3577"
CRS_WGS84 = "EPSG:4326"
CRS_GDA2020 = "EPSG:7844"

FIRMS_INSTRUMENTS = ["MODIS_C6_1"]
FIRMS_SATELLITES = ["Aqua", "Terra", "SNPP", "NOAA-20"]

DB_SCHEMA = {
    "refresh_log": {
        "date": "DATE",
        "dataset": "TEXT",
        "status": "TEXT",
        "rows_added": "INTEGER",
        "duration_s": "REAL",
    },
    "city_registry": {
        "city_id": "TEXT PRIMARY KEY",
        "name": "TEXT",
        "state": "TEXT",
        "lat": "REAL",
        "lon": "REAL",
        "waqi_station_id": "TEXT",
    },
    "download_manifest": {
        "dataset": "TEXT",
        "year": "INTEGER",
        "filename": "TEXT",
        "downloaded_at": "TIMESTAMP",
        "checksum": "TEXT",
    },
}
