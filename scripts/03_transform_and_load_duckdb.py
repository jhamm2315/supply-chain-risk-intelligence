from pathlib import Path
import sys
import pandas as pd
import duckdb
from pandas.errors import EmptyDataError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import RAW_DIR, DUCKDB_PATH


def safe_read_csv(path: Path, **kwargs) -> pd.DataFrame:
    """
    Read CSV safely. If file is empty, return an empty DataFrame.
    """
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path, **kwargs)
    except EmptyDataError:
        return pd.DataFrame()


def main():
    shipments = safe_read_csv(RAW_DIR / "shipments.csv", parse_dates=["created_ts", "planned_eta_ts"])
    route_summary = safe_read_csv(RAW_DIR / "route_summary.csv")
    weather_route_points = safe_read_csv(RAW_DIR / "weather_route_points.csv")
    acled_events = safe_read_csv(RAW_DIR / "acled_events.csv")

    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    con.execute("CREATE SCHEMA IF NOT EXISTS analytics;")

    # Register and load shipments
    con.register("shipments_df", shipments)
    con.execute("CREATE OR REPLACE TABLE raw.shipments AS SELECT * FROM shipments_df")

    # Register and load route summary
    con.register("route_summary_df", route_summary)
    con.execute("CREATE OR REPLACE TABLE raw.route_summary AS SELECT * FROM route_summary_df")

    # Register and load weather
    con.register("weather_route_points_df", weather_route_points)
    con.execute("CREATE OR REPLACE TABLE raw.weather_route_points AS SELECT * FROM weather_route_points_df")

    # Handle ACLED safely
    if acled_events.empty:
        con.execute("""
            CREATE OR REPLACE TABLE raw.acled_events AS
            SELECT
                CAST(NULL AS VARCHAR) AS event_id_cnty,
                CAST(NULL AS VARCHAR) AS event_date,
                CAST(NULL AS VARCHAR) AS country,
                CAST(NULL AS VARCHAR) AS admin1
            WHERE 1=0
        """)
    else:
        con.register("acled_events_df", acled_events)
        con.execute("CREATE OR REPLACE TABLE raw.acled_events AS SELECT * FROM acled_events_df")

    # Active shipments analytics table
    con.execute("""
        CREATE OR REPLACE TABLE analytics.active_shipments AS
        SELECT
            s.*,
            r.distance_m,
            r.duration_s,
            CASE
                WHEN s.delay_minutes >= 360 THEN 'High'
                WHEN s.delay_minutes >= 120 THEN 'Moderate'
                ELSE 'Low'
            END AS delay_risk_level
        FROM raw.shipments s
        LEFT JOIN raw.route_summary r
          ON s.route_id = r.route_id
    """)

    # Weather risk
    con.execute("""
        CREATE OR REPLACE TABLE analytics.weather_risk_summary AS
        SELECT
            route_id,
            point_type,
            AVG(temperature_2m) AS avg_temp,
            AVG(precipitation) AS avg_precipitation,
            AVG(wind_speed_10m) AS avg_wind_speed,
            CASE
                WHEN AVG(wind_speed_10m) >= 25 OR AVG(precipitation) >= 3 THEN 'High'
                WHEN AVG(wind_speed_10m) >= 15 OR AVG(precipitation) >= 1 THEN 'Moderate'
                ELSE 'Low'
            END AS weather_risk_level
        FROM raw.weather_route_points
        GROUP BY 1, 2
    """)

    # Conflict risk summary
    con.execute("""
        CREATE OR REPLACE TABLE analytics.conflict_risk_summary AS
        SELECT
            COUNT(*) AS total_conflict_events
        FROM raw.acled_events
    """)

    print("DuckDB supply chain warehouse load complete.")
    print(con.execute("SELECT COUNT(*) AS shipments FROM analytics.active_shipments").fetchdf())
    print(con.execute("SELECT COUNT(*) AS weather_rows FROM analytics.weather_risk_summary").fetchdf())
    print(con.execute("SELECT COUNT(*) AS acled_rows FROM raw.acled_events").fetchdf())

    con.close()


if __name__ == "__main__":
    main()
