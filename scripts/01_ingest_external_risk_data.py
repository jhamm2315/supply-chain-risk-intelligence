from pathlib import Path
import sys
from datetime import datetime
import json
import requests
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import (
    RAW_DIR,
    LOG_DIR,
    ORS_API_KEY,
    ACLED_API_KEY,
    ACLED_EMAIL,
    ORIGIN_DESTINATION_PAIRS,
)

ORS_DIRECTIONS_URL = "https://api.openrouteservice.org/v2/directions/driving-car"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ACLED_URL = "https://api.acleddata.com/acled/read"


def fetch_route(route: dict) -> dict:
    headers = {
        "Authorization": ORS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8",
    }
    body = {
        "coordinates": [
            [route["origin_lon"], route["origin_lat"]],
            [route["destination_lon"], route["destination_lat"]],
        ]
    }

    r = requests.post(ORS_DIRECTIONS_URL, headers=headers, json=body, timeout=60)
    r.raise_for_status()
    return r.json()


def fetch_weather(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "forecast_days": 3,
    }
    r = requests.get(OPEN_METEO_FORECAST_URL, params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def fetch_acled_events() -> pd.DataFrame:
    if not ACLED_API_KEY or not ACLED_EMAIL:
        print("[INFO] ACLED credentials not set. Skipping ACLED ingestion.")
        return pd.DataFrame()

    params = {
        "key": ACLED_API_KEY,
        "email": ACLED_EMAIL,
        "limit": 200,
    }

    r = requests.get(ACLED_URL, params=params, timeout=60)
    r.raise_for_status()
    payload = r.json()

    data = payload.get("data", [])
    return pd.DataFrame(data)


def main():
    if not ORS_API_KEY:
        raise ValueError("ORS_API_KEY is not set")

    ingest_log = []
    route_records = []
    weather_records = []

    for route in ORIGIN_DESTINATION_PAIRS:
        # Only road routes use ORS directly
        if route["mode"] == "road":
            route_geojson = fetch_route(route)
            route_path = RAW_DIR / f"route_{route['route_id']}.json"
            route_path.write_text(json.dumps(route_geojson))

            ingest_log.append({
                "source": "openrouteservice",
                "dataset": route["route_id"],
                "rows": 1,
                "path": str(route_path),
                "status": "LOADED",
            })

            features = route_geojson.get("features", [])
            if features:
                props = features[0].get("properties", {}).get("summary", {})
                route_records.append({
                    "route_id": route["route_id"],
                    "origin_name": route["origin_name"],
                    "destination_name": route["destination_name"],
                    "mode": route["mode"],
                    "distance_m": props.get("distance"),
                    "duration_s": props.get("duration"),
                })
        else:
            # Simulated summary for non-road modes
            route_records.append({
                "route_id": route["route_id"],
                "origin_name": route["origin_name"],
                "destination_name": route["destination_name"],
                "mode": route["mode"],
                "distance_m": None,
                "duration_s": None,
            })

            ingest_log.append({
                "source": "simulated_corridor",
                "dataset": route["route_id"],
                "rows": 1,
                "path": "N/A",
                "status": "SIMULATED",
            })

        # Weather for all routes at origin and destination
        for point_type, lat, lon, loc_name in [
            ("origin", route["origin_lat"], route["origin_lon"], route["origin_name"]),
            ("destination", route["destination_lat"], route["destination_lon"], route["destination_name"]),
        ]:
            weather_json = fetch_weather(lat, lon)
            hourly = weather_json.get("hourly", {})

            df = pd.DataFrame({
                "time": hourly.get("time", []),
                "temperature_2m": hourly.get("temperature_2m", []),
                "precipitation": hourly.get("precipitation", []),
                "wind_speed_10m": hourly.get("wind_speed_10m", []),
            })
            df["route_id"] = route["route_id"]
            df["point_type"] = point_type
            df["location_name"] = loc_name
            weather_records.append(df)

    # Save route summary
    route_summary_df = pd.DataFrame(route_records)
    route_summary_path = RAW_DIR / "route_summary.csv"
    route_summary_df.to_csv(route_summary_path, index=False)

    ingest_log.append({
        "source": "derived",
        "dataset": "route_summary",
        "rows": len(route_summary_df),
        "path": str(route_summary_path),
        "status": "LOADED",
    })

    # Save weather
    weather_df = pd.concat(weather_records, ignore_index=True) if weather_records else pd.DataFrame()
    weather_path = RAW_DIR / "weather_route_points.csv"
    weather_df.to_csv(weather_path, index=False)

    ingest_log.append({
        "source": "open-meteo",
        "dataset": "weather_route_points",
        "rows": len(weather_df),
        "path": str(weather_path),
        "status": "LOADED",
    })

    # Save ACLED
    acled_df = fetch_acled_events()
    acled_path = RAW_DIR / "acled_events.csv"
    acled_df.to_csv(acled_path, index=False)

    ingest_log.append({
        "source": "ACLED",
        "dataset": "acled_events",
        "rows": len(acled_df),
        "path": str(acled_path),
        "status": "LOADED" if not acled_df.empty else "SKIPPED_OR_EMPTY",
    })

    log_df = pd.DataFrame(ingest_log)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"supply_chain_ingestion_log_{ts}.csv"
    log_df.to_csv(log_path, index=False)

    print("External risk ingestion complete.")
    print(log_df)
    print(f"Saved ingestion log: {log_path}")


if __name__ == "__main__":
    main()
