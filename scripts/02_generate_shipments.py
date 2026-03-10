from pathlib import Path
import sys
from datetime import datetime, timedelta
import random
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import (
    RAW_DIR,
    ORIGIN_DESTINATION_PAIRS,
    MODE_CO2_FACTORS,
    SHIPMENT_STATUSES,
)

random.seed(42)
np.random.seed(42)


def generate_shipments(n_per_route: int = 25) -> pd.DataFrame:
    rows = []
    now = datetime.utcnow()

    for route in ORIGIN_DESTINATION_PAIRS:
        for i in range(1, n_per_route + 1):
            shipment_id = f"{route['route_id']}-S{i:03d}"
            weight_kg = round(random.uniform(50, 12000), 2)
            status = random.choices(
                SHIPMENT_STATUSES,
                weights=[35, 10, 10, 10, 10, 25],
                k=1
            )[0]

            planned_eta_hours = random.randint(12, 240)
            delay_minutes = max(0, int(np.random.normal(loc=180, scale=220)))
            current_progress_pct = min(99, max(1, int(np.random.normal(loc=55, scale=25))))

            current_lat = route["origin_lat"] + (
                (route["destination_lat"] - route["origin_lat"]) * current_progress_pct / 100
            )
            current_lon = route["origin_lon"] + (
                (route["destination_lon"] - route["origin_lon"]) * current_progress_pct / 100
            )

            distance_km = random.uniform(100, 12000)
            co2_est_kg = distance_km * weight_kg * MODE_CO2_FACTORS.get(route["mode"], 0.1) / 1000

            rows.append({
                "shipment_id": shipment_id,
                "route_id": route["route_id"],
                "origin_name": route["origin_name"],
                "destination_name": route["destination_name"],
                "mode": route["mode"],
                "weight_kg": weight_kg,
                "status": status,
                "created_ts": now - timedelta(hours=random.randint(1, 240)),
                "planned_eta_ts": now + timedelta(hours=planned_eta_hours),
                "delay_minutes": delay_minutes,
                "current_progress_pct": current_progress_pct,
                "current_lat": current_lat,
                "current_lon": current_lon,
                "distance_km": round(distance_km, 2),
                "co2_est_kg": round(co2_est_kg, 2),
            })

    return pd.DataFrame(rows)


def main():
    shipments = generate_shipments(n_per_route=25)
    out_path = RAW_DIR / "shipments.csv"
    shipments.to_csv(out_path, index=False)

    print("Synthetic shipment generation complete.")
    print(shipments.head())
    print(f"Saved shipments: {out_path}")


if __name__ == "__main__":
    main()
