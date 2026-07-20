import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
sys.path.insert(0, str(Path(__file__).parent))
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from agents.advisory_agent import generate_advisory
from agents.dispersion_agent import generate_dispersion_plume
from agents.enforcement_agent import generate_enforcement_list
from agents.coordinator_agent import coordinator
from cache.cache_store import get_historical_readings, get_last_live_fetch, get_latest_readings, get_seed_wards, init_db, log_fetch, store_reading
from ingestion.waqi_client import fetch_all_cities, fetch_city, get_configured_cities
from models.forecast import generate_forecast
from schemas import AdvisoryResponse, AdvisoryText, DataSource, ForecastEvaluation, ForecastPoint, ForecastResponse, HealthResponse, RegionalLanguage, StationReading, aqi_to_category, aqi_to_risk
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')
logger = logging.getLogger('vayunet')
_advisory_cache: dict = {}
app = FastAPI(title='VayuNet API', description='AI-Powered Urban Air Quality Intelligence — ET AI Hackathon 2.0', version='1.0.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])

@app.on_event('startup')
async def on_startup():
    init_db()
    logger.info('VayuNet started. Performing initial data fetch...')
    _refresh_all_cities()

def _refresh_all_cities():
    try:
        readings = fetch_all_cities()
        if readings:
            for r in readings:
                store_reading(r)
            log_fetch(success=True, source='waqi')
            logger.info('Live data fetched: %d station readings cached', len(readings))
        else:
            log_fetch(success=False, source='waqi')
            logger.warning('Live fetch returned no readings — using seed cache')
    except Exception as e:
        logger.error('Live fetch failed entirely: %s', e)
        log_fetch(success=False, source='waqi')
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    scheduler = BackgroundScheduler()
    scheduler.add_job(_refresh_all_cities, 'interval', minutes=15, id='refresh_all')

    @app.on_event('startup')
    async def start_scheduler():
        scheduler.start()
        logger.info('APScheduler started — refreshing every 15 minutes')

    @app.on_event('shutdown')
    async def stop_scheduler():
        scheduler.shutdown()
except ImportError:
    logger.warning('APScheduler not installed — no background refresh')

@app.get('/api/health', response_model=HealthResponse)
async def health():
    last_live = get_last_live_fetch()
    cities = get_configured_cities()
    return HealthResponse(status='ok', last_live_fetch=last_live, data_source=DataSource.WAQI if last_live else DataSource.CACHE, cities_loaded=cities)

@app.get('/api/stations')
async def list_stations(city: Optional[str]=Query(None, description='Filter by city name')):
    rows = get_latest_readings(city)
    if not rows:
        raise HTTPException(status_code=404, detail=f'No data found for city: {city}')
    result = []
    for r in rows:
        result.append({'station_id': r['station_id'], 'station_name': r.get('station_name', r['station_id']), 'city': r['city'], 'ward': r.get('ward'), 'lat': r.get('lat', 0), 'lon': r.get('lon', 0), 'aqi': r['aqi'], 'category': r['category'], 'dominant_pollutant': r.get('dominant_pollutant', 'PM2.5'), 'pollutants': {'pm25': r.get('pm25') or (r.get('pollutants') or {}).get('pm25'), 'pm10': r.get('pm10') or (r.get('pollutants') or {}).get('pm10'), 'no2': r.get('no2') or (r.get('pollutants') or {}).get('no2'), 'o3': r.get('o3') or (r.get('pollutants') or {}).get('o3')}, 'source': r.get('source', 'cache'), 'last_updated': r.get('last_updated', datetime.now(timezone.utc).isoformat())})
    return result

@app.get('/api/stations/{station_id}')
async def get_station(station_id: str):
    rows = get_latest_readings()
    station = next((r for r in rows if r['station_id'] == station_id), None)
    if not station:
        raise HTTPException(status_code=404, detail=f'Station not found: {station_id}')
    history = get_historical_readings(station_id, hours=168)
    daily: dict[str, list] = {}
    for h in history:
        day = (h.get('last_updated') or '')[:10]
        if day:
            daily.setdefault(day, []).append(float(h.get('aqi', 0)))
    sparkline = [{'date': day, 'avg_aqi': round(sum(vals) / len(vals), 1)} for day, vals in sorted(daily.items())[-7:] if vals]
    return {**station, 'pollutants': {'pm25': station.get('pm25'), 'pm10': station.get('pm10'), 'no2': station.get('no2'), 'o3': station.get('o3')}, 'sparkline_7d': sparkline}

@app.get('/api/dispersion')
async def get_dispersion(lat: float, lon: float, aqi: float):
    try:
        return generate_dispersion_plume(lat, lon, aqi)
    except Exception as e:
        logger.error(f'Dispersion calculation failed: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/api/forecast/{station_id}', response_model=ForecastResponse)
async def get_forecast(station_id: str, hours: int=Query(72, ge=24, le=72, description='Forecast horizon in hours')):
    history = get_historical_readings(station_id, hours=720)
    if not history:
        raise HTTPException(status_code=404, detail=f'No history for station: {station_id}')
    result = generate_forecast(station_id, history, horizon_hours=hours)
    return ForecastResponse(station_id=result['station_id'], generated_at=result['generated_at'], model=result['model'], horizon_hours=result['horizon_hours'], points=[ForecastPoint(**p) for p in result['points']], evaluation=ForecastEvaluation(**result['evaluation']))

@app.get('/api/advisory/{ward_id}', response_model=AdvisoryResponse)
async def get_advisory(ward_id: str, language: str=Query('ta', description='Regional language code: ta, kn, hi')):
    all_wards = get_seed_wards()
    ward_meta = next((w for w in all_wards if w.get('ward_id') == ward_id), None)
    if not ward_meta:
        raise HTTPException(status_code=404, detail=f'Ward not found: {ward_id}')
    ward_name = ward_meta['name']
    city = None
    for c in ['Delhi', 'Mumbai', 'Kolkata', 'Chennai', 'Bengaluru', 'Hyderabad', 'Ahmedabad', 'Pune']:
        if c.lower() in ward_id:
            city = c
            break
    readings = get_latest_readings(city)
    ward_station = next((r for r in readings if r.get('ward') == ward_name or ward_id in r.get('station_id', '')), readings[0] if readings else None)
    if not ward_station:
        raise HTTPException(status_code=404, detail=f'No AQI data for ward: {ward_id}')
    current_aqi = float(ward_station.get('aqi', 150))
    category = ward_station.get('category', aqi_to_category(current_aqi).value)
    dominant_pollutant = ward_station.get('dominant_pollutant', 'PM2.5')
    context_flags = ward_meta.get('context_flags', [])
    valid_languages = ['ta', 'kn', 'hi']
    lang = language if language in valid_languages else 'ta'
    aqi_bucket = round(current_aqi / 10) * 10
    cache_key = (ward_id, lang, aqi_bucket)
    if cache_key in _advisory_cache:
        logger.info('Advisory cache hit for %s', ward_id)
        advisory_text = _advisory_cache[cache_key]
        forecast_peak = current_aqi
        return AdvisoryResponse(ward=ward_name, current_aqi=current_aqi, forecast_peak_aqi=forecast_peak, risk_level=aqi_to_risk(current_aqi), context_flags=context_flags, advisory=AdvisoryText(**advisory_text))
    try:
        history = get_historical_readings(ward_station['station_id'], hours=720)
        forecast_result = generate_forecast(ward_station['station_id'], history, horizon_hours=24)
        forecast_peak = max((p['predicted_aqi'] for p in forecast_result['points']), default=current_aqi)
    except Exception:
        forecast_peak = current_aqi
    advisory_text = generate_advisory(ward=ward_name, current_aqi=current_aqi, aqi_category=category, forecast_peak_aqi=forecast_peak, dominant_pollutant=dominant_pollutant, context_flags=context_flags, language=lang)
    _advisory_cache[cache_key] = advisory_text
    return AdvisoryResponse(ward=ward_name, current_aqi=current_aqi, forecast_peak_aqi=forecast_peak, risk_level=aqi_to_risk(current_aqi), context_flags=context_flags, advisory=AdvisoryText(**advisory_text))

@app.get('/api/wards')
async def list_wards(city: Optional[str]=Query(None)):
    all_wards = get_seed_wards(city)
    readings = get_latest_readings(city)
    ward_aqi: dict[str, list[float]] = {}
    for r in readings:
        wname = r.get('ward')
        if wname:
            ward_aqi.setdefault(wname, []).append(float(r.get('aqi', 0)))
    result = []
    for w in all_wards:
        aqi_vals = ward_aqi.get(w['name'], [])
        avg_aqi = round(sum(aqi_vals) / len(aqi_vals), 1) if aqi_vals else 150.0
        result.append({'ward_id': w['ward_id'], 'name': w['name'], 'lat': w['lat'], 'lon': w['lon'], 'avg_aqi': avg_aqi, 'category': aqi_to_category(avg_aqi).value, 'context_flags': w.get('context_flags', [])})
    return result

@app.get('/api/enforcement')
async def get_enforcement(city: Optional[str]=Query(None, description='Filter by city')):
    readings = get_latest_readings(city)
    if not readings:
        return {'plans': [], 'agent_logs': []}
    result = coordinator.coordinate_enforcement(city, readings)
    return result

@app.get('/')
async def root():
    return {'service': 'VayuNet API', 'docs': '/docs', 'version': '1.0.0', 'problem_statement': 'ET AI Hackathon 2.0 — Problem Statement 5'}