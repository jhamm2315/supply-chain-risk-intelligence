from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
EXPORT_DIR = BASE_DIR / "data" / "exports"
LOG_DIR = BASE_DIR / "logs"
NOTEBOOK_DIR = BASE_DIR / "notebooks"

for d in [RAW_DIR, PROCESSED_DIR, EXPORT_DIR, LOG_DIR, NOTEBOOK_DIR]:
    d.mkdir(parents=True, exist_ok=True)

DUCKDB_PATH = BASE_DIR / "supply_chain_risk_intelligence.duckdb"

ORS_API_KEY = os.getenv("ORS_API_KEY")
ACLED_API_KEY = os.getenv("ACLED_API_KEY")
ACLED_EMAIL = os.getenv("ACLED_EMAIL")

ORIGIN_DESTINATION_PAIRS = [
    {
        "route_id": "R001",
        "origin_name": "Port of Los Angeles",
        "origin_lat": 33.7363,
        "origin_lon": -118.2630,
        "destination_name": "Denver Distribution Center",
        "destination_lat": 39.7392,
        "destination_lon": -104.9903,
        "mode": "road",
    },
    {
        "route_id": "R002",
        "origin_name": "Port of Rotterdam",
        "origin_lat": 51.9550,
        "origin_lon": 4.1427,
        "destination_name": "Frankfurt Hub",
        "destination_lat": 50.1109,
        "destination_lon": 8.6821,
        "mode": "rail",
    },
    {
        "route_id": "R003",
        "origin_name": "Port of Singapore",
        "origin_lat": 1.2644,
        "origin_lon": 103.8223,
        "destination_name": "Dubai Logistics City",
        "destination_lat": 25.0657,
        "destination_lon": 55.1713,
        "mode": "ocean",
    },
]

MODE_CO2_FACTORS = {
    "road": 0.120,
    "rail": 0.030,
    "ocean": 0.015,
    "parcel": 0.180,
}

SHIPMENT_STATUSES = [
    "In Transit",
    "At Port",
    "At Rail Terminal",
    "At Distribution Center",
    "Out for Delivery",
    "Delayed",
]
