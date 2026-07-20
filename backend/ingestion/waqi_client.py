import logging
import os
from datetime import datetime, timezone
from typing import Optional
import requests
from schemas import aqi_to_category, DataSource, PollutantReading, StationReading
logger = logging.getLogger(__name__)
WAQI_BASE = 'https://api.waqi.info'
TIMEOUT = 8
CITY_STATIONS = {'Delhi': [{'slug': 'delhi/anand-vihar', 'id': 'delhi_anand_vihar', 'name': 'Anand Vihar', 'ward': 'East Delhi', 'lat': 28.6469, 'lon': 77.3164}, {'slug': 'delhi/iti-jahangirpuri', 'id': 'delhi_iti_jahangirpuri', 'name': 'ITI Jahangirpuri', 'ward': 'North West Delhi', 'lat': 28.7328, 'lon': 77.1706}, {'slug': 'delhi/delhi-institute-of-tool-engineering--wazirpur', 'id': 'delhi_wazirpur', 'name': 'Wazirpur', 'ward': 'North West Delhi', 'lat': 28.6997, 'lon': 77.1654}], 'Mumbai': [{'slug': 'india/mumbai/kurla', 'id': 'mumbai_kurla', 'name': 'Kurla', 'ward': 'L Ward', 'lat': 19.0649, 'lon': 72.8807}, {'slug': 'india/mumbai/sion', 'id': 'mumbai_sion', 'name': 'Sion', 'ward': 'F North', 'lat': 19.039, 'lon': 72.8619}, {'slug': 'india/mumbai/chhatrapati-shivaji-intl.-airport-t2', 'id': 'mumbai_airport', 'name': 'Airport T2', 'ward': 'K East', 'lat': 19.0974, 'lon': 72.8742}], 'Kolkata': [{'slug': 'india/kolkata/ballygunge', 'id': 'kolkata_ballygunge', 'name': 'Ballygunge', 'ward': 'South Kolkata', 'lat': 22.5263, 'lon': 88.363}, {'slug': 'india/kolkata/jadavpur', 'id': 'kolkata_jadavpur', 'name': 'Jadavpur', 'ward': 'South Kolkata', 'lat': 22.4955, 'lon': 88.3709}], 'Chennai': [{'slug': 'chennai//royapuram', 'id': 'chennai_royapuram', 'name': 'Royapuram', 'ward': 'Royapuram Zone', 'lat': 13.1136, 'lon': 80.2954}, {'slug': 'chennai//kodungaiyur', 'id': 'chennai_kodungaiyur', 'name': 'Kodungaiyur', 'ward': 'Thiru. Vi. Ka. Nagar', 'lat': 13.1362, 'lon': 80.2458}, {'slug': 'chennai//manali', 'id': 'chennai_manali', 'name': 'Manali', 'ward': 'Manali Zone', 'lat': 13.1631, 'lon': 80.2612}], 'Bengaluru': [{'slug': 'india/bengaluru/hombegowda-nagar', 'id': 'bengaluru_hombegowda', 'name': 'Hombegowda Nagar', 'ward': 'South Bengaluru', 'lat': 12.9348, 'lon': 77.5954}, {'slug': 'india/bangalore/btm', 'id': 'bengaluru_btm', 'name': 'BTM Layout', 'ward': 'South Bengaluru', 'lat': 12.9166, 'lon': 77.6101}], 'Hyderabad': [{'slug': 'india/hyderabad/somajiguda', 'id': 'hyderabad_somajiguda', 'name': 'Somajiguda', 'ward': 'Central Hyderabad', 'lat': 17.4249, 'lon': 78.455}, {'slug': 'india/hyderabad/sanathnagar', 'id': 'hyderabad_sanathnagar', 'name': 'Sanathnagar', 'ward': 'West Hyderabad', 'lat': 17.4399, 'lon': 78.4216}], 'Ahmedabad': [{'slug': 'india/ahmedabad/maninagar', 'id': 'ahmedabad_maninagar', 'name': 'Maninagar', 'ward': 'South Ahmedabad', 'lat': 22.9961, 'lon': 72.6033}, {'slug': 'india/ahmedabad/chandkheda', 'id': 'ahmedabad_chandkheda', 'name': 'Chandkheda', 'ward': 'West Ahmedabad', 'lat': 23.1098, 'lon': 72.5855}], 'Pune': [{'slug': 'pune/shivajinagar', 'id': 'pune_shivajinagar', 'name': 'Shivajinagar', 'ward': 'Central Pune', 'lat': 18.5308, 'lon': 73.8475}, {'slug': 'pune/katraj', 'id': 'pune_katraj', 'name': 'Katraj', 'ward': 'South Pune', 'lat': 18.4529, 'lon': 73.856}]}

def _extract_pollutants(iaqi: dict) -> PollutantReading:

    def _val(key: str) -> Optional[float]:
        return iaqi.get(key, {}).get('v')
    return PollutantReading(pm25=_val('pm25'), pm10=_val('pm10'), no2=_val('no2'), o3=_val('o3'), so2=_val('so2'), co=_val('co'))

def _dominant_pollutant(iaqi: dict) -> str:
    for p in ['pm25', 'pm10', 'no2', 'o3', 'so2', 'co']:
        if p in iaqi and iaqi[p].get('v') is not None:
            return p.upper().replace('PM25', 'PM2.5')
    return 'PM2.5'

def fetch_station(slug: str, meta: dict, token: str) -> Optional[dict]:
    url = f'{WAQI_BASE}/feed/{slug}/?token={token}'
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if data.get('status') != 'ok':
            logger.warning('WAQI non-ok status for %s: %s', slug, data.get('data'))
            return None
        d = data['data']
        aqi_val = float(d.get('aqi', 0))
        iaqi = d.get('iaqi', {})
        pollutants = _extract_pollutants(iaqi)
        geo = d.get('city', {}).get('geo', [meta['lat'], meta['lon']])
        lat = float(geo[0]) if geo else meta['lat']
        lon = float(geo[1]) if geo else meta['lon']
        time_str = d.get('time', {}).get('iso', datetime.now(timezone.utc).isoformat())
        reading = StationReading(station_id=meta['id'], station_name=meta['name'], city=meta.get('city', slug.split('/')[0].title()), ward=meta.get('ward'), lat=lat, lon=lon, aqi=aqi_val, category=aqi_to_category(aqi_val), dominant_pollutant=_dominant_pollutant(iaqi), pollutants=pollutants, source=DataSource.WAQI, last_updated=time_str)
        return reading.model_dump()
    except requests.RequestException as e:
        logger.error('WAQI fetch failed for %s: %s', slug, e)
        return None
    except Exception as e:
        logger.error('WAQI parse error for %s: %s', slug, e)
        return None

def fetch_city(city: str) -> list[dict]:
    token = os.environ.get('WAQI_TOKEN', '')
    if not token:
        logger.warning('WAQI_TOKEN not set — skipping live fetch')
        return []
    stations = CITY_STATIONS.get(city, [])
    results = []
    for station_meta in stations:
        reading = fetch_station(station_meta['slug'], {**station_meta, 'city': city}, token)
        if reading:
            results.append(reading)
    logger.info('WAQI fetched %d/%d stations for %s', len(results), len(stations), city)
    return results

def fetch_all_cities() -> list[dict]:
    all_readings = []
    for city in CITY_STATIONS:
        all_readings.extend(fetch_city(city))
    return all_readings

def get_configured_cities() -> list[str]:
    return list(CITY_STATIONS.keys())