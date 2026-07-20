# VayuNet 🌫️
### AI-Powered Urban Air Quality Intelligence
**ET AI Hackathon 2.0 — Problem Statement 5**

VayuNet turns India's air quality data — public, government-collected, but largely unacted on — into a live geospatial, predictive, and personally actionable intelligence layer for cities and citizens.

---

## What It Does

| Component | What it delivers |
|-----------|-----------------|
| **Live AQI Map** | Real CPCB station data on an interactive map, color-coded on the official 6-category scale |
| **Forecast Agent** | 72-hour hyperlocal AQI prediction (Prophet + weather regressors), with honest RMSE vs. baseline evaluation |
| **Advisory Agent** | Gemini-powered plain-language health advisory in English, Tamil, Kannada, or Hindi — grounded only in verified AQI data |

---

## Quick Start

### 1. Get API Keys (do this first)

| Key | Get it here | Wait time |
|-----|-------------|-----------|
| `WAQI_TOKEN` | https://aqicn.org/data-platform/token/ | Instant |
| `GEMINI_API_KEY` | https://aistudio.google.com/app/apikey | Instant |
| `OPENWEATHER_API_KEY` | https://openweathermap.org/api | Instant |
| `OPENAQ_API_KEY` | https://explore.openaq.org/register | ~10 min |
| `DATAGOV_API_KEY` | https://data.gov.in | ~30 min |

### 2. Configure environment

```bash
# In the vayunet/ root
copy .env.example .env
# Edit .env and paste your keys
```

### 3. Install & Run

**Backend:**
```powershell
cd vayunet\backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend (new terminal):**
```powershell
cd vayunet\frontend
npm install
npm run dev
```

**Or use the one-click script (Windows):**
```powershell
.\run.ps1
```

App opens at: **http://localhost:5173**
API docs at: **http://localhost:8000/docs**

---

## Offline / Demo Mode

The app **never depends on live network access during a demo**. If any API call fails or times out, it automatically falls back to `backend/cache/seed_data.json` — 72 hours of realistic AQI readings for Delhi, Mumbai, and Chennai. The UI shows a "Cached" badge honestly when this happens.

**Before going on stage:** Run the backend with your real keys and let it populate the SQLite cache. Then you can demo from cache even if venue Wi-Fi fails.

---

## Architecture

```
WAQI / CPCB  →  waqi_client.py      ┐
data.gov.in  →  datagov_client.py   ├─→ cache_store.py (SQLite)
OpenAQ v3    →  openaq_client.py    ┘        │
OpenWeatherMap → weather_client.py           │
                                             ↓
                              forecast.py (Prophet + weather regressors)
                              advisory_agent.py (Gemini + system prompt)
                                             │
                                    FastAPI (/api/*)
                                             │
                          React + Leaflet + Recharts Frontend
```

---

## API Routes

| Route | Purpose |
|-------|---------|
| `GET /api/stations?city=Delhi` | Live station readings |
| `GET /api/stations/{id}` | Station detail + 7-day sparkline |
| `GET /api/forecast/{id}?hours=72` | 72hr forecast + RMSE |
| `GET /api/advisory/{ward_id}?language=ta` | AI health advisory |
| `GET /api/wards?city=Chennai` | Ward AQI aggregation |
| `GET /api/health` | Live vs. cached status |

---

## Forecast Accuracy

The forecast model reports two RMSE values visible in the UI:
- **Model RMSE** — error of the Prophet/moving-average forecast on the held-out 48hr window
- **Baseline RMSE** — error of a naive persistence model (tomorrow = today same hour)

A real improvement of 15–20% over the baseline is a credible, verifiable performance claim for judge Q&A.

---

## Data Sources

- **WAQI / aqicn.org** — aggregates CPCB's 586+ monitoring stations; primary real-time source
- **data.gov.in CPCB** — official Government of India open data; used for pitch credibility
- **OpenAQ v3** — historical measurements for forecast model training
- **OpenWeatherMap** — wind speed, humidity for dispersion-aware forecasting

---

## Advisory Agent Safety

The Gemini advisory agent is **constrained by design**:
1. System prompt forbids inventing AQI numbers, locations, or health claims outside the provided JSON
2. Only CPCB's published health implication text is used as grounding
3. JSON output is validated; if invalid, the agent retries with a stricter instruction
4. A rule-based template fallback ensures the UI never shows a broken advisory

---

## Judge Q&A Cheatsheet

| Question | Answer |
|----------|--------|
| "Is this real data?" | Yes — WAQI (CPCB-affiliated), data.gov.in, OpenAQ. Show the `/api/health` badge timestamp. |
| "How accurate is your forecast?" | RMSE shown on screen. Modest real improvement (15–20%) over a persistence baseline is more credible than unverified high-accuracy claims. |
| "What if the LLM hallucinates?" | Agent is constrained to only use structured JSON input. Template fallback adds another safety layer. |
| "How does it scale?" | New city = new station ID config file. Zero code changes. |
| "What's Phase 2?" | Source attribution (satellite + traffic), enforcement prioritization, multi-city comparative dashboard — all pre-architected. |
