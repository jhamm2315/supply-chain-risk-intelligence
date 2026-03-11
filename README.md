# OmniEdge Supply Chain Risk Intelligence Platform

AI-enhanced logistics intelligence system built to help leadership teams monitor shipment risk, anticipate SLA breaches, evaluate rerouting options, and quantify carbon impact across multimodal transport networks.

This project simulates a modern supply chain control tower by combining external route intelligence, weather disruption signals, operational shipment modeling, and AI-driven recommendations into a single decision-support workflow.

---

## Why This Project Matters

Supply chain leaders are under pressure from every direction:

- delivery delays and SLA failures
- weather-related disruption
- geopolitical instability
- rising transportation costs
- carbon accountability and sustainability reporting
- fragmented visibility across modes and corridors

Most organizations still operate with siloed logistics data, reactive workflows, and limited decision support.

This platform was built to demonstrate what a more intelligent operating model can look like.

It provides a structured analytics workflow that enables decision-makers to answer questions such as:

- Which shipments are at the highest risk right now?
- Which routes are most exposed to disruption?
- Where is the network most likely to miss service commitments?
- Which transport modes are driving the highest emissions?
- What actions should operations leadership take next?

---

## Executive Summary

The OmniEdge Supply Chain Risk Intelligence Platform is a consulting-style analytics solution designed for supply chain operations, logistics strategy, and executive risk oversight.

The platform combines:

- shipment simulation across road, rail, ocean, and parcel logistics
- external routing intelligence
- weather disruption monitoring
- optional geopolitical conflict integration
- ETA and SLA breach risk modeling
- carbon-aware transport analysis
- AI-generated shipment and route recommendations

The result is a Director-level decision support system that translates fragmented operational inputs into structured risk intelligence and recommended action.

---

## Core Capabilities

### 1. Shipment Risk Intelligence
Identifies operational exposure at the shipment level using delay, weather, and corridor conditions.

### 2. SLA Breach Modeling
Estimates service-level breach probability and classifies shipment and route exposure into actionable risk bands.

### 3. Route Risk Monitoring
Aggregates weather conditions and route-level disruption signals to identify vulnerable transport corridors.

### 4. Carbon Impact Analysis
Estimates shipment emissions by mode and highlights lower-emission alternatives where possible.

### 5. AI Decision Support
Generates shipment-level and route-level recommendations that explain risk, ETA pressure, and carbon tradeoffs in executive language.

### 6. Executive Insight Generation
Produces summary outputs suitable for leadership review, operational escalation, and consulting-style reporting.

---

## Business Questions This Platform Answers

This project is designed to support executive decision-making around questions like:

- Where is the current network most exposed?
- Which route should be escalated first?
- How much service-level pressure exists across active shipments?
- What is the highest-emission transport mode in the current network?
- Which shipments need rerouting or immediate intervention?
- Which actions reduce both delay exposure and carbon intensity?

---

## Solution Architecture

External APIs and Operational Inputs  
↓  
Route Intelligence and Weather Ingestion  
↓  
Synthetic Shipment and Corridor Modeling  
↓  
DuckDB Analytics Warehouse  
↓  
Risk Scoring and KPI Output Layer  
↓  
AI Recommendation Engine  
↓  
Executive Analytics Notebook and Decision Outputs

---

## Project Components

### Data Ingestion Layer
Collects and stages external intelligence inputs:

- route intelligence from OpenRouteService
- weather forecasts from Open-Meteo
- optional conflict intelligence from ACLED

### Operational Simulation Layer
Generates realistic active shipment records including:

- shipment IDs
- origin and destination
- current estimated location
- mode of transport
- delay minutes
- ETA characteristics
- estimated CO2 impact

### Warehouse and Analytics Layer
Loads processed operational and risk data into DuckDB and builds analytical tables for:

- active shipments
- weather risk
- route risk
- emissions summaries
- disruption summaries

### AI Decision Layer
Produces:

- shipment-level recommendations
- route-level decision summaries
- SLA breach intelligence
- reroute scenarios
- executive network summaries

### Analysis Layer
The notebook translates pipeline outputs into leadership-ready insights, flags exceptions, and summarizes network health.

---

## Project Structure

```text
supply-chain-risk-intelligence/
│
├── config/
│   └── settings.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   ├── executive_insights.csv
│   ├── project_notes.md
│   └── supply_chain_analytic_summary.xlsx
│
├── logs/
│
├── scripts/
│   ├── 01_ingest_external_risk_data.py
│   ├── 02_generate_shipments.py
│   ├── 03_transform_and_load_duckdb.py
│   ├── 04_build_kpi_outputs.py
│   └── 05_generate_ai_recommendations.py
│
├── sql/
│   └── analytics_views.sql
│
├── supply_chain_intelligence_analysis.ipynb
├── supply_chain_risk_intelligence.duckdb
├── requirements.txt
└── README.md
