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
from models.grid_forecaster import generate_city_1km_grid_forecast
from models.traffic_model import get_traffic_forecast
from models.seasonal_calendar import get_active_seasonal_events, get_seasonal_multiplier
from models.land_use import get_land_use_zone, LAND_USE_ZONES
from models.construction_registry import get_nearby_construction_sites, ACTIVE_CONSTRUCTION_PERMITS
from models.industrial_cems import get_nearby_industrial_stacks, INDUSTRIAL_STACK_CEMS
from models.multi_city_intelligence import get_multi_city_intelligence
from models.vulnerability_engine import get_ward_vulnerability
from agents.broadcast_agent import generate_multi_channel_broadcast
from agents.source_attribution_agent import attribute_sources
from ingestion.satellite_client import get_thermal_anomalies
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

@app.get('/api/forecast/grid')
async def get_grid_forecast(
    city: str = Query('Delhi', description='Target city name'),
    hours: int = Query(24, ge=1, le=72, description='Forecast horizon in hours')
):
    readings = get_latest_readings(city)
    if not readings:
        readings = get_latest_readings("Delhi")
    station_forecasts = {}
    for r in readings:
        sid = r['station_id']
        history = get_historical_readings(sid, hours=720)
        try:
            fc = generate_forecast(sid, history, horizon_hours=hours, city=city)
            station_forecasts[sid] = fc.get('points', [])
        except Exception:
            station_forecasts[sid] = []
    grid_geojson = generate_city_1km_grid_forecast(city, readings, station_forecasts, target_hour=hours)
    return grid_geojson

@app.get('/api/forecast/{station_id}', response_model=ForecastResponse)
async def get_forecast(station_id: str, hours: int=Query(72, ge=24, le=72, description='Forecast horizon in hours')):
    history = get_historical_readings(station_id, hours=720)
    if not history:
        raise HTTPException(status_code=404, detail=f'No history for station: {station_id}')
    result = generate_forecast(station_id, history, horizon_hours=hours)
    return ForecastResponse(station_id=result['station_id'], generated_at=result['generated_at'], model=result['model'], horizon_hours=result['horizon_hours'], points=[ForecastPoint(**p) for p in result['points']], evaluation=ForecastEvaluation(**result['evaluation']))

@app.get('/api/advisory/broadcast')
async def get_advisory_broadcast(
    ward_id: str = Query(..., description='Ward ID or Name'),
    language: str = Query('ta', description='Regional language code')
):
    all_wards = get_seed_wards()
    ward_meta = next((w for w in all_wards if w.get('ward_id') == ward_id or ward_id.lower() in w.get('name','').lower()), all_wards[0] if all_wards else {})
    ward_name = ward_meta.get('name', ward_id)
    
    readings = get_latest_readings()
    ward_station = next((r for r in readings if r.get('ward') == ward_name or ward_id in r.get('station_id', '')), readings[0] if readings else {})
    
    current_aqi = float(ward_station.get('aqi', 180.0))
    category = ward_station.get('category', 'Moderate')
    dominant = ward_station.get('dominant_pollutant', 'PM2.5')
    flags = ward_meta.get('context_flags', ['school_nearby'])
    
    return generate_multi_channel_broadcast(
        ward=ward_name,
        current_aqi=current_aqi,
        aqi_category=category,
        forecast_peak_aqi=current_aqi + 35.0,
        dominant_pollutant=dominant,
        context_flags=flags,
        language=language
    )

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



@app.get('/api/traffic/forecast')
async def get_traffic_prediction(
    city: str = Query('Delhi', description='Target city name'),
    hours: int = Query(72, ge=24, le=72, description='Horizon hours')
):
    return {
        "city": city,
        "horizon_hours": hours,
        "traffic_series": get_traffic_forecast(city, horizon_hours=hours)
    }

@app.get('/api/calendar/emissions')
async def get_seasonal_emissions(
    city: str = Query('Delhi', description='Target city name')
):
    active = get_active_seasonal_events(city)
    multiplier = get_seasonal_multiplier(city)
    return {
        "city": city,
        "active_events": active,
        "combined_seasonal_multiplier": multiplier,
        "risk_level": "ELEVATED" if multiplier > 1.2 else ("NORMAL" if multiplier >= 0.8 else "FAVORABLE")
    }

@app.get('/api/attribution/details')
async def get_attribution_details(
    station_id: str = Query(..., description='Station ID to evaluate')
):
    readings = get_latest_readings()
    station = next((r for r in readings if r['station_id'] == station_id), None)
    if not station:
        raise HTTPException(status_code=404, detail=f'Station not found: {station_id}')
        
    lat = float(station.get('lat', 0))
    lon = float(station.get('lon', 0))
    
    sources = attribute_sources(station)
    land_use = get_land_use_zone(lat, lon) if lat and lon else {}
    construction_sites = get_nearby_construction_sites(lat, lon, radius_km=4.0) if lat and lon else []
    industrial_stacks = get_nearby_industrial_stacks(lat, lon, radius_km=5.0) if lat and lon else []
    satellite_data = get_thermal_anomalies(lat, lon, radius_km=10.0) if lat and lon else {}
    
    return {
        "station_id": station_id,
        "station_name": station.get('station_name', station_id),
        "city": station.get('city'),
        "aqi": station.get('aqi'),
        "category": station.get('category'),
        "lat": lat, "lon": lon,
        "land_use": land_use,
        "sources": sources,
        "evidence_layers": {
            "construction_permits": construction_sites,
            "industrial_stacks": industrial_stacks,
            "satellite_thermal_anomalies": satellite_data
        }
    }

@app.get('/api/attribution/layers')
async def get_attribution_map_layers(
    city: str = Query('Delhi', description='Target city name')
):
    city_const = [c for c in ACTIVE_CONSTRUCTION_PERMITS if city.lower() in c['city'].lower()]
    city_ind = [i for i in INDUSTRIAL_STACK_CEMS if city.lower() in i['city'].lower()]
    city_land = [l for l in LAND_USE_ZONES if city.lower() in l['city'].lower()]
    
    # Query satellite thermal hotspots near city center
    center_lat = 28.6139 if city.lower() == 'delhi' else 19.0760
    center_lon = 77.2090 if city.lower() == 'delhi' else 72.8777
    thermal = get_thermal_anomalies(center_lat, center_lon, radius_km=25.0)
    
    return {
        "city": city,
        "land_use_zones": city_land,
        "construction_permits": city_const,
        "industrial_stacks": city_ind,
        "satellite_thermal_hotspots": thermal.get("incidents", [])
    }

@app.get('/api/cities/intelligence')
async def get_cities_comparative_intelligence():
    return get_multi_city_intelligence()

@app.get('/api/vulnerability/ward')
async def get_ward_vulnerability_data(
    ward_id: str = Query(..., description='Ward ID or Name'),
    aqi: float = Query(180.0, description='Current AQI')
):
    return get_ward_vulnerability(ward_id, current_aqi=aqi, forecast_peak_aqi=aqi + 35.0)



@app.get('/')
async def root():
    return {'service': 'VayuNet API', 'docs': '/docs', 'version': '1.0.0', 'problem_statement': 'ET AI Hackathon 2.0 — Problem Statement 5'}