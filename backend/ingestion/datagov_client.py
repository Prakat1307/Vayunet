import logging
import os
from datetime import datetime, timezone
from typing import Optional
import requests
from schemas import aqi_to_category, DataSource, PollutantReading, StationReading
logger = logging.getLogger(__name__)
DATAGOV_BASE = 'https://api.data.gov.in/resource'
RESOURCE_ID = '3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69'
TIMEOUT = 10
CITY_MAP = {'Delhi': ['Delhi', 'New Delhi'], 'Mumbai': ['Mumbai', 'Navi Mumbai'], 'Chennai': ['Chennai']}

def fetch_city(city: str) -> list[dict]:
    api_key = os.environ.get('DATAGOV_API_KEY', '')
    if not api_key:
        logger.warning('DATAGOV_API_KEY not set — skipping')
        return []
    city_aliases = CITY_MAP.get(city, [city])
    results = []
    for alias in city_aliases:
        url = f'{DATAGOV_BASE}/{RESOURCE_ID}?api-key={api_key}&format=json&limit=20&filters[city]={alias}'
        try:
            resp = requests.get(url, timeout=TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            records = data.get('records', [])
            for rec in records:
                try:
                    aqi_val = float(rec.get('pollutant_avg', 0) or 0)
                    if aqi_val <= 0:
                        continue
                    lat = float(rec.get('latitude', 0) or 0)
                    lon = float(rec.get('longitude', 0) or 0)
                    if lat == 0 and lon == 0:
                        continue
                    pollutant_id = str(rec.get('pollutant_id', 'PM2.5')).upper()
                    station_id = f"datagov_{rec.get('station', '').lower().replace(' ', '_').replace(',', '')}"
                    last_update = rec.get('last_update', datetime.now(timezone.utc).isoformat())
                    reading = StationReading(station_id=station_id, station_name=rec.get('station', 'Unknown'), city=city, ward=None, lat=lat, lon=lon, aqi=aqi_val, category=aqi_to_category(aqi_val), dominant_pollutant=pollutant_id, pollutants=PollutantReading(pm25=aqi_val if 'PM2.5' in pollutant_id else None, pm10=aqi_val if 'PM10' in pollutant_id else None, no2=aqi_val if 'NO2' in pollutant_id else None, o3=aqi_val if 'OZONE' in pollutant_id or 'O3' in pollutant_id else None), source=DataSource.DATAGOV, last_updated=last_update)
                    results.append(reading.model_dump())
                except Exception as parse_err:
                    logger.debug('Skip datagov record: %s', parse_err)
        except requests.RequestException as e:
            logger.error('data.gov.in fetch failed for %s: %s', alias, e)
    logger.info('data.gov.in fetched %d records for %s', len(results), city)
    return results