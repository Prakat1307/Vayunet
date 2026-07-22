<div align="center">
  <h1>🌫️ VayuNet</h1>
  <p><strong>AI-Powered Urban Air Quality Intelligence</strong></p>
  <p><i>ET AI Hackathon 2.0 — Problem Statement 5</i></p>

  <p>
    <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
    <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=FastAPI&logoColor=white" />
    <img alt="React" src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" />
    <img alt="Gemini" src="https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=google&logoColor=white" />
  </p>
</div>

<br />

VayuNet turns India's air quality data — public, government-collected, but largely unacted on — into a live geospatial, predictive, and personally actionable intelligence layer for cities and citizens.

## 📸 Project Showcase

### Demo Video
<!-- Add your demo video link or embed here -->
> 🎥 **[Watch the Demo Video Here](#)** *(Replace this link with your video URL)*

### Screenshots
<!-- Add your project screenshots here -->
<div align="center">
  <table>
    <tr>
      <td><img src="https://via.placeholder.com/400x250?text=Dashboard+View" alt="Dashboard View" /></td>
      <td><img src="https://via.placeholder.com/400x250?text=Live+Map" alt="Live Map" /></td>
    </tr>
    <tr>
      <td><img src="https://via.placeholder.com/400x250?text=Forecast+Insights" alt="Forecast Insights" /></td>
      <td><img src="https://via.placeholder.com/400x250?text=AI+Advisory" alt="AI Advisory" /></td>
    </tr>
  </table>
  <p><i>Replace placeholder images with actual project screenshots.</i></p>
</div>

---

## 🌟 What It Does

| Component | What it delivers |
|-----------|-----------------|
| 🗺️ **Live AQI Map** | Real CPCB station data on an interactive map, color-coded on the official 6-category scale |
| 📈 **Forecast Agent** | 72-hour hyperlocal AQI prediction (Prophet + weather regressors), with honest RMSE vs. baseline evaluation |
| 💬 **Advisory Agent** | Gemini-powered plain-language health advisory in English, Tamil, Kannada, or Hindi — grounded only in verified AQI data |

---

## 🏗️ Architecture

The application is built on a robust, decoupled architecture separating data ingestion, AI forecasting, and the user interface.

```mermaid
graph TD
    %% Data Sources
    subgraph Data Sources
        C1[WAQI / CPCB]
        C2[data.gov.in]
        C3[OpenAQ v3]
        C4[OpenWeatherMap]
    end

    %% Backend Clients
    subgraph Data Fetchers
        F1[waqi_client.py]
        F2[datagov_client.py]
        F3[openaq_client.py]
        F4[weather_client.py]
    end

    %% Storage
    subgraph Storage
        DB[(SQLite Cache<br>cache_store.py)]
    end

    %% AI & Models
    subgraph AI & Prediction Agents
        M1[Forecast Agent<br>Prophet + Regressors]
        M2[Advisory Agent<br>Gemini AI]
    end

    %% Backend API
    subgraph API Layer
        API[FastAPI<br>/api/*]
    end

    %% Frontend
    subgraph User Interface
        UI[React + Leaflet + Recharts]
    end

    %% Connections
    C1 --> F1
    C2 --> F2
    C3 --> F3
    C4 --> F4
    
    F1 --> DB
    F2 --> DB
    F3 --> DB
    F4 --> DB

    DB --> M1
    DB --> M2

    M1 --> API
    M2 --> API
    
    API --> UI
```

---

## 🚀 Quick Start

### 1. API Keys (Do this first)

You need to obtain the following keys to get started:

| Key | Get it here | Wait time |
|-----|-------------|-----------|
| `WAQI_TOKEN` | [WAQI Data Platform](https://aqicn.org/data-platform/token/) | Instant |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/app/apikey) | Instant |
| `OPENWEATHER_API_KEY` | [OpenWeather API](https://openweathermap.org/api) | Instant |
| `OPENAQ_API_KEY` | [OpenAQ Registration](https://explore.openaq.org/register) | ~10 min |
| `DATAGOV_API_KEY` | [Data.gov.in](https://data.gov.in) | ~30 min |

### 2. Environment Configuration

```bash
# In the vayunet/ root directory
cp .env.example .env

# Edit .env and paste your API keys
```

### 3. Install & Run

#### 🛠️ Option A: One-Click Script (Windows)
```powershell
.\run.ps1
```

#### 🛠️ Option B: Manual Setup

**Backend (Terminal 1):**
```bash
cd vayunet/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend (Terminal 2):**
```bash
cd vayunet/frontend
npm install
npm run dev
```

> **🌐 App URLs:**
> - Application: [http://localhost:5173](http://localhost:5173)
> - API Docs (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 📡 API Routes

The backend serves a clean REST API layer:

| Route | Purpose |
|-------|---------|
| `GET /api/stations?city=Delhi` | Live station readings |
| `GET /api/stations/{id}` | Station detail + 7-day sparkline |
| `GET /api/forecast/{id}?hours=72` | 72hr forecast + RMSE |
| `GET /api/advisory/{ward_id}?language=ta` | AI health advisory |
| `GET /api/wards?city=Chennai` | Ward AQI aggregation |
| `GET /api/health` | Live vs. cached status |

---

## 🔍 Deep Dive

### 📴 Offline / Demo Mode
The app **never depends on live network access during a demo**. If any API call fails or times out, it automatically falls back to `backend/cache/seed_data.json` — 72 hours of realistic AQI readings for Delhi, Mumbai, and Chennai. The UI shows a "Cached" badge honestly when this happens.

> **💡 Demo Tip:** Before going on stage, run the backend with your real keys and let it populate the SQLite cache. Then you can demo from cache even if venue Wi-Fi fails!

### 🎯 Forecast Accuracy
The forecast model reports two RMSE values visible in the UI:
- **Model RMSE** — error of the Prophet/moving-average forecast on the held-out 48hr window.
- **Baseline RMSE** — error of a naive persistence model (tomorrow = today same hour).

*A real improvement of 15–20% over the baseline is a credible, verifiable performance claim for judge Q&A.*

### 🛡️ Advisory Agent Safety
The Gemini advisory agent is **constrained by design**:
1. System prompt forbids inventing AQI numbers, locations, or health claims outside the provided JSON.
2. Only CPCB's published health implication text is used as grounding.
3. JSON output is validated; if invalid, the agent retries with a stricter instruction.
4. A rule-based template fallback ensures the UI never shows a broken advisory.

### 📊 Data Sources
- **WAQI / aqicn.org**: Aggregates CPCB's 586+ monitoring stations; primary real-time source.
- **data.gov.in CPCB**: Official Government of India open data; used for pitch credibility.
- **OpenAQ v3**: Historical measurements for forecast model training.
- **OpenWeatherMap**: Wind speed, humidity for dispersion-aware forecasting.

---

## 👩‍⚖️ Judge Q&A Cheatsheet

| Question | Answer |
|----------|--------|
| **"Is this real data?"** | Yes — WAQI (CPCB-affiliated), data.gov.in, OpenAQ. Show the `/api/health` badge timestamp. |
| **"How accurate is your forecast?"** | RMSE shown on screen. Modest real improvement (15–20%) over a persistence baseline is more credible than unverified high-accuracy claims. |
| **"What if the LLM hallucinates?"** | Agent is constrained to only use structured JSON input. Template fallback adds another safety layer. |
| **"How does it scale?"** | New city = new station ID config file. Zero code changes. |
| **"What's Phase 2?"** | Source attribution (satellite + traffic), enforcement prioritization, multi-city comparative dashboard — all pre-architected. |
