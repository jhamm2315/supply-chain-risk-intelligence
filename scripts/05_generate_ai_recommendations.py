from pathlib import Path
import sys
from datetime import datetime, timezone
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from config.settings import PROCESSED_DIR, MODE_CO2_FACTORS


MODE_REROUTE_OPTIONS = {
    "road": "rail",
    "rail": "road",
    "ocean": "rail",
    "parcel": "road",
}

# Simple heuristic SLA targets by mode
MODE_SLA_TARGET_HOURS = {
    "road": 72,
    "rail": 120,
    "ocean": 240,
    "parcel": 48,
}


def compute_shipment_risk_score(delay_minutes: float, weather_risk_score: float) -> int:
    delay_component = min(60, max(0, delay_minutes / 10))
    weather_component = {
        1: 10,
        2: 25,
        3: 40
    }.get(int(weather_risk_score) if pd.notna(weather_risk_score) else 1, 10)

    total_score = int(round(delay_component + weather_component))
    return min(total_score, 100)


def map_risk_band(score: int) -> str:
    if score >= 75:
        return "Critical"
    elif score >= 50:
        return "High"
    elif score >= 25:
        return "Moderate"
    return "Low"


def estimate_adjusted_eta_hours(delay_minutes: float) -> float:
    return round(delay_minutes / 60.0, 2)


def estimate_elapsed_hours(created_ts: str) -> float:
    created = pd.to_datetime(created_ts, utc=True, errors="coerce")
    now = pd.Timestamp.now(tz="UTC")
    if pd.isna(created):
        return 0.0
    return round((now - created).total_seconds() / 3600, 2)


def estimate_total_transit_hours(elapsed_hours: float, adjusted_eta_hours: float) -> float:
    return round(elapsed_hours + adjusted_eta_hours, 2)


def compute_sla_breach_probability(
    estimated_total_transit_hours: float,
    sla_target_hours: float,
    shipment_risk_score: int
) -> float:
    if sla_target_hours <= 0:
        return 0.0

    ratio = estimated_total_transit_hours / sla_target_hours
    base = 0.15 if ratio <= 1 else min(0.85, 0.15 + ((ratio - 1) * 0.75))
    risk_adj = shipment_risk_score / 200.0  # up to +0.5
    prob = min(0.99, max(0.01, base + risk_adj))
    return round(prob, 3)


def classify_sla_breach_risk(prob: float) -> str:
    if prob >= 0.75:
        return "Critical"
    elif prob >= 0.50:
        return "High"
    elif prob >= 0.25:
        return "Moderate"
    return "Low"


def simulate_reroute(mode: str, adjusted_eta_hours: float, co2_est_kg: float) -> tuple:
    reroute_mode = MODE_REROUTE_OPTIONS.get(mode, mode)

    current_factor = MODE_CO2_FACTORS.get(mode, 0.1)
    reroute_factor = MODE_CO2_FACTORS.get(reroute_mode, current_factor)

    # Heuristic ETA effect by alternate mode
    if mode == "road" and reroute_mode == "rail":
        eta_delta = -4.0
    elif mode == "rail" and reroute_mode == "road":
        eta_delta = 6.0
    elif mode == "ocean" and reroute_mode == "rail":
        eta_delta = -12.0
    elif mode == "parcel" and reroute_mode == "road":
        eta_delta = 2.0
    else:
        eta_delta = 0.0

    reroute_eta_hours = max(0.0, round(adjusted_eta_hours + eta_delta, 2))

    if current_factor > 0:
        reroute_co2_delta_pct = round(((reroute_factor - current_factor) / current_factor) * 100, 1)
    else:
        reroute_co2_delta_pct = 0.0

    reroute_co2_est_kg = round(co2_est_kg * (1 + (reroute_co2_delta_pct / 100.0)), 2)

    return reroute_mode, reroute_eta_hours, reroute_co2_delta_pct, reroute_co2_est_kg


def get_recommended_action(
    risk_band: str,
    weather_risk_level: str,
    sla_breach_risk: str,
    reroute_mode: str,
    reroute_eta_hours: float,
    adjusted_eta_hours: float,
    reroute_co2_delta_pct: float,
) -> str:
    if sla_breach_risk in ["Critical", "High"]:
        if reroute_eta_hours < adjusted_eta_hours:
            return (
                f"SLA exposure is elevated. Recommend evaluating reroute via {reroute_mode}, "
                f"which may reduce ETA to ~{reroute_eta_hours} hours."
            )
        return (
            f"SLA exposure is elevated. Prioritize operational escalation, proactive customer communication, "
            f"and exception monitoring."
        )

    if weather_risk_level == "High":
        return f"Weather conditions suggest immediate corridor review and contingency planning via {reroute_mode}."

    if reroute_co2_delta_pct < 0:
        return f"Current shipment is operationally stable; consider {reroute_mode} as a lower-emission alternative."

    return "Continue current movement plan with standard monitoring."


def get_carbon_recommendation(mode: str, reroute_mode: str, reroute_co2_delta_pct: float) -> str:
    if reroute_co2_delta_pct < 0:
        return (
            f"Switching from {mode} to {reroute_mode} could reduce estimated emissions by "
            f"~{abs(reroute_co2_delta_pct):.1f}%."
        )
    elif reroute_co2_delta_pct > 0:
        return (
            f"Alternate mode {reroute_mode} would increase estimated emissions by "
            f"~{reroute_co2_delta_pct:.1f}%."
        )
    return f"Current mode {mode} and alternate mode {reroute_mode} have similar modeled emissions."


def build_recommendation_text(row: pd.Series) -> str:
    return (
        f"Delay exposure is {row['delay_minutes']} minutes with a {row['risk_band']} operational risk profile. "
        f"Weather risk on this corridor is {row['weather_risk_level']}. "
        f"SLA breach probability is {row['sla_breach_probability']:.1%} ({row['sla_breach_risk']}). "
        f"{row['recommended_action']} "
        f"{row['carbon_recommendation']}"
    )


def main():
    shipments = pd.read_csv(PROCESSED_DIR / "active_shipments.csv")
    route_risk = pd.read_csv(PROCESSED_DIR / "route_risk_summary.csv")
    emissions_summary = pd.read_csv(PROCESSED_DIR / "emissions_summary.csv")

    merged = shipments.merge(route_risk, on="route_id", how="left")

    merged["weather_risk_score"] = merged["weather_risk_score"].fillna(1)
    merged["weather_risk_level"] = merged["weather_risk_level"].fillna("Low")

    merged["shipment_risk_score"] = merged.apply(
        lambda r: compute_shipment_risk_score(r["delay_minutes"], r["weather_risk_score"]),
        axis=1
    )
    merged["risk_band"] = merged["shipment_risk_score"].apply(map_risk_band)
    merged["adjusted_eta_hours"] = merged["delay_minutes"].apply(estimate_adjusted_eta_hours)

    merged["sla_target_hours"] = merged["mode"].map(MODE_SLA_TARGET_HOURS).fillna(72)
    merged["elapsed_hours"] = merged["created_ts"].apply(estimate_elapsed_hours)
    merged["estimated_total_transit_hours"] = merged.apply(
        lambda r: estimate_total_transit_hours(r["elapsed_hours"], r["adjusted_eta_hours"]),
        axis=1
    )

    merged["sla_breach_probability"] = merged.apply(
        lambda r: compute_sla_breach_probability(
            r["estimated_total_transit_hours"],
            r["sla_target_hours"],
            r["shipment_risk_score"],
        ),
        axis=1
    )
    merged["sla_breach_risk"] = merged["sla_breach_probability"].apply(classify_sla_breach_risk)

    reroute_results = merged.apply(
        lambda r: simulate_reroute(r["mode"], r["adjusted_eta_hours"], r["co2_est_kg"]),
        axis=1,
        result_type="expand"
    )
    reroute_results.columns = [
        "reroute_mode",
        "reroute_eta_hours",
        "reroute_co2_delta_pct",
        "reroute_co2_est_kg",
    ]
    merged = pd.concat([merged, reroute_results], axis=1)

    merged["recommended_action"] = merged.apply(
        lambda r: get_recommended_action(
            r["risk_band"],
            r["weather_risk_level"],
            r["sla_breach_risk"],
            r["reroute_mode"],
            r["reroute_eta_hours"],
            r["adjusted_eta_hours"],
            r["reroute_co2_delta_pct"],
        ),
        axis=1
    )

    merged["carbon_recommendation"] = merged.apply(
        lambda r: get_carbon_recommendation(
            r["mode"],
            r["reroute_mode"],
            r["reroute_co2_delta_pct"],
        ),
        axis=1
    )

    merged["recommendation"] = merged.apply(build_recommendation_text, axis=1)

    shipment_decision_intelligence = merged[[
        "shipment_id",
        "route_id",
        "mode",
        "status",
        "delay_minutes",
        "delay_risk_level",
        "weather_risk_score",
        "weather_risk_level",
        "shipment_risk_score",
        "risk_band",
        "adjusted_eta_hours",
        "sla_target_hours",
        "elapsed_hours",
        "estimated_total_transit_hours",
        "sla_breach_probability",
        "sla_breach_risk",
        "reroute_mode",
        "reroute_eta_hours",
        "reroute_co2_delta_pct",
        "reroute_co2_est_kg",
        "co2_est_kg",
        "recommended_action",
        "carbon_recommendation",
        "recommendation",
    ]].copy()

    route_decision_summary = (
        shipment_decision_intelligence
        .groupby("route_id", as_index=False)
        .agg(
            shipment_count=("shipment_id", "count"),
            avg_risk_score=("shipment_risk_score", "mean"),
            max_risk_score=("shipment_risk_score", "max"),
            avg_delay_minutes=("delay_minutes", "mean"),
            avg_adjusted_eta_hours=("adjusted_eta_hours", "mean"),
            avg_sla_breach_probability=("sla_breach_probability", "mean"),
        )
    )

    route_decision_summary["route_risk_band"] = route_decision_summary["avg_risk_score"].round().astype(int).apply(map_risk_band)
    route_decision_summary["route_sla_breach_risk"] = route_decision_summary["avg_sla_breach_probability"].apply(classify_sla_breach_risk)

    total_shipments = len(shipment_decision_intelligence)
    critical_shipments = int((shipment_decision_intelligence["risk_band"] == "Critical").sum())
    high_shipments = int((shipment_decision_intelligence["risk_band"] == "High").sum())
    avg_delay = round(shipment_decision_intelligence["delay_minutes"].mean(), 1)
    highest_risk_route = route_decision_summary.sort_values("avg_risk_score", ascending=False).iloc[0]
    highest_co2_mode = emissions_summary.sort_values("total_co2_kg", ascending=False).iloc[0]
    highest_sla_route = route_decision_summary.sort_values("avg_sla_breach_probability", ascending=False).iloc[0]

    executive_summary = f"""
Supply Chain Executive Decision Summary

Total active shipments analyzed: {total_shipments}
Critical-risk shipments: {critical_shipments}
High-risk shipments: {high_shipments}
Average shipment delay (minutes): {avg_delay}

Highest-risk route: {highest_risk_route['route_id']}
Average route risk score: {round(highest_risk_route['avg_risk_score'], 1)}
Route risk band: {highest_risk_route['route_risk_band']}

Highest SLA-risk route: {highest_sla_route['route_id']}
Average SLA breach probability: {highest_sla_route['avg_sla_breach_probability']:.1%}
SLA breach risk band: {highest_sla_route['route_sla_breach_risk']}

Highest-emission mode: {highest_co2_mode['mode']}
Total estimated CO2 (kg): {round(highest_co2_mode['total_co2_kg'], 2)}

My interpretation:
The network is currently most exposed on route {highest_risk_route['route_id']}, while route {highest_sla_route['route_id']} shows the greatest modeled service-level breach pressure. Operational focus should prioritize ETA stabilization, targeted reroute analysis, and emissions reduction opportunities in the highest-intensity transport mode.
""".strip()

    shipment_decision_intelligence.to_csv(PROCESSED_DIR / "shipment_decision_intelligence.csv", index=False)
    route_decision_summary.to_csv(PROCESSED_DIR / "route_decision_summary.csv", index=False)
    shipment_decision_intelligence[[
        "shipment_id", "route_id", "risk_band", "sla_breach_probability", "sla_breach_risk", "recommendation"
    ]].to_csv(PROCESSED_DIR / "shipment_recommendations.csv", index=False)

    summary_path = PROCESSED_DIR / "executive_supply_chain_summary.txt"
    summary_path.write_text(executive_summary)

    print("AI decision intelligence outputs created:")
    print("- shipment_recommendations.csv")
    print("- shipment_decision_intelligence.csv")
    print("- route_decision_summary.csv")
    print("- executive_supply_chain_summary.txt")
    print()
    print(shipment_decision_intelligence.head())
    print()
    print(route_decision_summary.head())
    print()
    print(executive_summary)


if __name__ == "__main__":
    main()
