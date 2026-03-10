from pathlib import Path
import sys
import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import DUCKDB_PATH, PROCESSED_DIR


def main():
    con = duckdb.connect(str(DUCKDB_PATH))

    active_shipments = con.execute("""
        SELECT
            shipment_id,
            route_id,
            origin_name,
            destination_name,
            mode,
            status,
            created_ts,
            planned_eta_ts,
            delay_minutes,
            delay_risk_level,
            current_lat,
            current_lon,
            distance_km,
            co2_est_kg
        FROM analytics.active_shipments
        ORDER BY shipment_id
    """).fetchdf()

    route_risk_summary = con.execute("""
        SELECT
            w.route_id,
            MAX(
                CASE
                    WHEN w.weather_risk_level = 'High' THEN 3
                    WHEN w.weather_risk_level = 'Moderate' THEN 2
                    ELSE 1
                END
            ) AS weather_risk_score,
            MAX(w.weather_risk_level) AS weather_risk_level
        FROM analytics.weather_risk_summary w
        GROUP BY 1
        ORDER BY 1
    """).fetchdf()

    emissions_summary = con.execute("""
        SELECT
            mode,
            COUNT(*) AS shipment_count,
            AVG(co2_est_kg) AS avg_co2_kg,
            SUM(co2_est_kg) AS total_co2_kg
        FROM analytics.active_shipments
        GROUP BY 1
        ORDER BY total_co2_kg DESC
    """).fetchdf()

    disruption_events_near_route = con.execute("""
        SELECT
            total_conflict_events
        FROM analytics.conflict_risk_summary
    """).fetchdf()

    active_shipments.to_csv(PROCESSED_DIR / "active_shipments.csv", index=False)
    route_risk_summary.to_csv(PROCESSED_DIR / "route_risk_summary.csv", index=False)
    emissions_summary.to_csv(PROCESSED_DIR / "emissions_summary.csv", index=False)
    disruption_events_near_route.to_csv(PROCESSED_DIR / "disruption_events_near_route.csv", index=False)

    print("KPI outputs created:")
    print("- active_shipments.csv")
    print("- route_risk_summary.csv")
    print("- emissions_summary.csv")
    print("- disruption_events_near_route.csv")
    print()
    print(active_shipments.head())
    print(route_risk_summary.head())
    print(emissions_summary.head())

    con.close()


if __name__ == "__main__":
    main()
