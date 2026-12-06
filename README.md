<div align="center">

# Krishi-Sathi

### AI Precision Agriculture Platform — Satellite-to-Field Nudges for Smallholder Farmers

**Sentinel-2 STAC Imagery • Open-Meteo Weather • Soil Moisture, Pest Anomaly & Yield Models • AMD Ryzen™ AI NPU ONNX Export • 5-Language Farmer Nudges • 3D Three.js Globe**

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white)
![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-Ryzen_AI_NPU-ED1C24?style=flat-square&logo=amd&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D_Globe-111827?style=flat-square&logo=threedotjs&logoColor=white)
![Tests](https://img.shields.io/badge/Pytest-22_Passing-10B981?style=flat-square&logo=pytest&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

*Built for the AMD Pervasive AI Developer Contest*

[Overview](#what-is-krishi-sathi) · [Architecture](#architecture) · [Key Features](#key-features) · [Pilot Sites](#pilot-sites-6) · [Quick Start](#quick-start) · [API Reference](#api-endpoints) · [Roadmap](#future-scalability--production-roadmap)

</div>

---

## What is Krishi-Sathi?

**Krishi-Sathi** (Farmer's Companion) is an AI-first precision agriculture SaaS platform that bridges the gap between satellite imagery and actionable intelligence for India's 38M+ smallholder farmers.

The platform pairs **Sentinel-2 multispectral imagery** (via Copernicus STAC) and **Open-Meteo weather** with three physics-informed analytical models — **Soil Moisture Estimator**, **Pest Anomaly Detector**, and **Multi-Factor Yield Forecaster** — alongside a **PyTorch-to-ONNX export pipeline** targeting INT8 PTQ edge deployment on **AMD Ryzen™ AI NPU** via ONNX Runtime.

---

## Future Scalability & Production Roadmap

As Krishi-Sathi scales from pilot to production, the platform roadmap is designed for progressive capability expansion:

- **Google Maps Engine Integration** — For near-term production deployment, we intend to integrate **Google Maps Engine** to enable highly precise, field-level tracking and geospatial analytics beyond what current open-source tile layers offer. This will allow agronomists and farm managers to pinpoint micro-zones within fields with satellite-grade accuracy.

- **Proprietary Tracking Points Map System** — As we scale further, we plan to build our own **proprietary map and tracking system** purpose-built for agriculture. This system will be simpler to use, more intuitive for drawing field boundaries and observation boxes, and far more advanced than generic mapping tools — tailored specifically for crop monitoring, soil sampling grids, and pest surveillance zones.

- **Dedicated Mobile & Web Apps** — Once scale reaches critical mass, we will launch **dedicated standalone applications** (Android, iOS, and progressive web app) exclusively for the Krishi-Sathi service, offering offline-first field data capture, push-notification nudges, and a streamlined farmer-first UX.

- **Regional Hub Network** — Each district will have its own **regional hub** with a local AMD Ryzen AI edge node, enabling in-person **workshops, training sessions, and nationwide seminars** for plant doctors, extension officers, and farmer producer organizations (FPOs). These hubs will serve as the ground-level bridge between satellite intelligence and on-farm action.

- **Dashboard Redesign via Field Surveys** — Before the next major dashboard iteration, we will conduct structured **surveys with plant doctors, farm managers, and extension workers** to understand their real-world workflows, pain points, and data priorities. The dashboard will then be **reorganized and redesigned** based on these insights to deliver a more intuitive, role-specific, and actionable user experience.

---

## Key Features

| Feature | Description |
|---------|-------------|
| **3D Interactive Globe** | Three.js globe with 6 pilot site markers, satellite orbit trails, connection arcs, starfield, and zone-level agricultural analytics |
| **Farmer View** | Simplified dashboard with health score ring, crop advisory, today's actions, weather, water balance, crop timeline, and alert digest |
| **Manager View** | Detailed analytics with NDVI/NDWI charts, soil moisture, anomaly detection, yield forecasts, and Leaflet field map |
| **Crop Advisory** | Growth-stage-aware recommendations based on crop phenology models (Wheat, Rice, Sorghum, Cotton) |
| **Analytical ML & ONNX Export** | Multi-parameter Soil Moisture estimator (24 features), 8-index Pest Anomaly Detector, 7-factor Yield Forecaster, plus PyTorch → ONNX export for Ryzen AI NPU |
| **Water Balance** | Rainfall vs ETc vs irrigation demand calculator with daily balance tracking |
| **Crop Phenology Timeline** | Visual crop stage timeline with Kc values, progress bars, and estimated harvest dates |
| **Alert Digest** | Executive summary of critical NDVI declines, low moisture, and pest anomalies |
| **Site Comparison** | Side-by-side comparison of any two pilot sites across all metrics |
| **Command Palette** | Ctrl+K quick navigation with search, keyboard shortcuts (F/M/G/E), and toast notifications |
| **CSV Data Export** | One-click download of field data, indices, moisture, yield, and risk levels |
| **Irrigation Nudges** | Multilingual SMS/WhatsApp nudges in English, Hindi, Punjabi, Kannada, Telugu (including rainfed conservation nudges) |
| **Satellite Search** | Live STAC API integration with Copernicus Data Space for Sentinel-2 & Sentinel-1 imagery |
| **Weather Integration** | Open-Meteo API for 7-day forecasts, ET₀, and rainfall tracking |
| **AMD Ryzen AI NPU** | ONNX export pipeline with INT8 PTQ targeting `VitisAIExecutionProvider` (with CPU fallback) |
| **Premium Footer** | Tech stack showcase, data sources, keyboard shortcut hints, live system health |

---

## Architecture

```mermaid
flowchart TB
    subgraph DATA["Earth Observation & Weather Ingestion"]
        S2["Sentinel-2 L2A<br/>Copernicus STAC API"] --> PIPE["pipeline.py<br/>NDVI · NDWI · LSWI · BSI · RECI"]
        OM["Open-Meteo API<br/>7-Day Forecast · ET0 · Rain"] --> PIPE
        PIPE --> DB[("SQLite Time-Series DB<br/>Fields · Observations · Anomalies")]
    end

    subgraph MODELS["Analytical Models & Edge ONNX Pipeline (models.py)"]
        DB --> SMC["Soil Moisture Estimator<br/>(24-Feature + PyTorch -> ONNX Export)"]
        DB --> PEST["Pest Anomaly Detector<br/>(8 Spectral Indices)"]
        DB --> YIELD["Multi-Factor Yield Forecaster<br/>(7-Factor Phenology)"]
    end

    subgraph DELIVERY["Multilingual Nudges & Interactive Dashboard"]
        SMC & PEST & YIELD --> NUDGE["nudge_engine.py<br/>EN · HI · PA · KN · TE<br/>Irrigation, Rainfed & Pest Alerts"]
        SMC & PEST & YIELD --> API["app.py (Flask REST API)<br/>Hardened CORS · Localhost Default"]
        NUDGE --> API
        API --> UI["Web Console<br/>Three.js 3D Globe · Leaflet Maps · Chart.js"]
    end
```

---

## Pilot Sites (6)

| # | Site | State | Agro-Zone | Crops |
|---|------|-------|-----------|-------|
| 1 | ICRISAT Hyderabad | Telangana | Semi-Arid Deccan | Sorghum, Cotton |
| 2 | Ludhiana | Punjab | Indo-Gangetic Plains | Wheat, Rice |
| 3 | Nashik | Maharashtra | Western Plateau | Cotton, Sorghum |
| 4 | TNAU Coimbatore | Tamil Nadu | Western Ghats Foothills | Rice, Cotton |
| 5 | Bhopal | Madhya Pradesh | Central Highlands | Wheat, Sorghum |
| 6 | Varanasi | Uttar Pradesh | Indo-Gangetic Plains | Rice, Wheat |

---

## Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/Pratyush-bit69/krishi-sathi.git
cd krishi-sathi

# Install dependencies
pip install -r requirements.txt

# Run the server (binds to 127.0.0.1:5000 by default; set FLASK_HOST / FLASK_DEBUG / CORS_ORIGINS as needed)
python app.py
```

Open **http://localhost:5000** in your browser.

---

## Project Structure

```
├── app.py              # Flask server (25+ API endpoints)
├── config.py           # Pilot sites, crop profiles, thresholds
├── models.py           # ML models (SMC CNN, Pest Detector, Yield Forecaster)
├── nudge_engine.py     # Irrigation & pest alert nudge generation
├── pipeline.py         # Satellite data pipeline & spectral indices
├── requirements.txt    # Python dependencies
├── static/
│   ├── index.html      # Full SPA with hero + dual dashboard views
│   ├── app.js          # Globe, cursor, charts, rendering logic
│   └── style.css       # Premium dark theme with glassmorphism
└── .gitignore
```

---

## Analytical Models & ONNX Export

In local/demo mode, `models.py` runs physics-informed analytical models calibrated per agro-climatic zone and crop profile, paired with a PyTorch-to-ONNX export workflow for edge deployment.

### 1. Soil Moisture Estimator (`SoilMoistureCNN`)
- **Runtime Model**: Physics-informed 24-feature analytical model combining spectral water/vegetation indices (NDVI, NDWI, EVI, SAVI, MSAVI, NDRE, GNDVI, LSWI, NBR, BSI, CIG, RECI), derived features (LAI, fCover, VPD), 7/14/30-day rainfall, ET₀, crop Kc, irrigation type, and agro-zone calibration
- **Production ONNX Export**: PyTorch multi-branch architecture blueprint (`artifacts/export_smc_to_onnx.py`) and exported ONNX graph (`artifacts/krishi_sathi_smc_v2.onnx`, opset 17, INT8 PTQ target for AMD Ryzen AI NPU)
- **Output**: Volumetric soil moisture (%) with confidence score and component breakdown (target MAE < 4%)

### 2. Pest Anomaly Detector (`PestAnomalyDetector`)
- **Method**: Unsupervised multi-index spectral change detection with temporal derivative (acceleration) analysis
- **Features**: NDVI, EVI, NDRE, LSWI, GNDVI, RECI, CIG drops plus phenology growth-lag deviation
- **Alert Types**: `pest_damage`, `water_stress`, `nutrient_deficiency`, `disease`, `ndvi_drop`, `growth_lag`, `chlorophyll_stress`, `accelerating_decline`

### 3. Yield Forecaster (`YieldForecaster`)
- **Method**: 7-factor analytical model (25+ features across vegetation vigor, water availability, canopy health, weather/GDD/VPD, soil cover, temporal trend, and anomaly count)
- **Output**: Predicted yield (t/ha & total tonnes), uncertainty band, and multi-factor risk score

---

## AMD Ryzen AI Integration

```python
# ONNX Runtime with Ryzen AI NPU
providers = [
    ("VitisAIExecutionProvider", {"config_file": "vaip_config.json"}),
    "CPUExecutionProvider",  # fallback
]
session = ort.InferenceSession("model_int8.onnx", providers=providers)
```

- **Target Device**: AMD Ryzen AI 9 HX 375
- **Quantization**: INT8 Post-Training Quantization
- **ONNX Opset**: 17
- **Execution Provider**: VitisAIExecutionProvider (XDNA™ NPU)

### Model Artifact Storage

The production export workflow now stores model artifacts under:

- `artifacts/krishi_sathi_smc_v2.onnx` (generated ONNX model)
- `artifacts/export_smc_to_onnx.py` (export script)
- `artifacts/model_export_manifest.json` (export metadata/status)

You can trigger artifact generation via API:

- `POST /api/model/export-artifact`

You can inspect deployment metadata and artifact availability via:

- `GET /api/model/info`

---

## APIs & Endpoints

### External APIs
- **Copernicus Data Space** — Sentinel-2 L2A / Sentinel-1 GRD via STAC API
- **Open-Meteo** — Weather forecasts, ET₀, rainfall history
- **Leaflet + CARTO** — Dark tile basemaps for field visualization

### Platform API (25+ endpoints)
| Endpoint | Description |
|----------|-------------|
| `/api/info` | Application metadata, supported crops, and model stack |
| `/api/sites` | Pilot site definitions and field metadata |
| `/api/crops` | Supported crop profiles and growth-stage Kc curves |
| `/api/dashboard/<site>` | Full dashboard data (indices, moisture, anomalies, weather, yield) |
| `/api/indices/<field>` | Spectral index time series (13 indices) and summary stats |
| `/api/soil-moisture/<field>` | Multi-parameter soil moisture estimate for a field |
| `/api/anomalies/<field>` | Multi-index spectral pest/stress anomaly detection |
| `/api/yield/<field>` | 7-factor yield forecast with uncertainty and risk breakdown |
| `/api/nudges/<site>` | Multilingual irrigation, rainfed conservation, and pest alert nudges |
| `/api/advisory/<site>` | Growth-stage and season-aware crop advisory |
| `/api/weather/<site>` | Historical weather, rainfall, and ET₀ from Open-Meteo |
| `/api/water-balance/<field>` | Rainfall vs ETc vs irrigation demand |
| `/api/crop-calendar/<site>` | Crop phenology calendar with Kc values |
| `/api/compare/<a>/<b>` | Side-by-side site comparison |
| `/api/alerts/digest/<site>` | Prioritized alert severity digest |
| `/api/export/<site>` | CSV data export |
| `/api/model/info` | Model configuration and ONNX artifact status |
| `/api/model/export-artifact` | Generate ONNX export script, model artifact, and manifest (`POST`) |
| `/api/health` | System health (DB connectivity, uptime) |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, Flask, SQLite (WAL mode) |
| ML Models | NumPy, Analytical + PyTorch ONNX export |
| Frontend | Vanilla JS, Three.js, Chart.js, Leaflet |
| Styling | CSS3 Glassmorphism, Google Fonts (Lora, Space Grotesk, JetBrains Mono) |
| Deployment | ONNX Runtime, AMD Ryzen AI NPU |
| Data | Sentinel-2, Open-Meteo, Custom crop phenology |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>Krishi-Sathi — From Satellite Orbit to Farmer's Field</strong><br>
  <em>Built for the AMD Pervasive AI Developer Contest</em>
</p>
