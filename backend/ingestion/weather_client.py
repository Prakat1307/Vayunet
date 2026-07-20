import logging
import os
from typing import Optional
import requests
logger = logging.getLogger(__name__)
OWM_BASE = 'https://api.openweathermap.org/data/2.5'
TIMEOUT = 8

def fetch_weather(lat: float, lon: float) -> Optional[dict]:
    api_key = os.environ.get('OPENWEATHER_API_KEY', '')
    if not api_key:
        logger.warning('OPENWEATHER_API_KEY not set — returning default weather')
        return _default_weather()
    url = f'{OWM_BASE}/weather'
    params = {'lat': lat, 'lon': lon, 'appid': api_key, 'units': 'metric'}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        return {'wind_speed': data.get('wind', {}).get('speed', 2.0), 'wind_deg': data.get('wind', {}).get('deg', 180), 'humidity': data.get('main', {}).get('humidity', 65), 'temperature': data.get('main', {}).get('temp', 28.0), 'pressure': data.get('main', {}).get('pressure', 1013)}
    except requests.RequestException as e:
        logger.error('OWM fetch failed for (%s, %s): %s', lat, lon, e)
        return _default_weather()
    except Exception as e:
        logger.error('OWM parse error: %s', e)
        return _default_weather()

def fetch_forecast(lat: float, lon: float) -> list[dict]:
    api_key = os.environ.get('OPENWEATHER_API_KEY', '')
    if not api_key:
        return []
    url = f'{OWM_BASE}/forecast'
    params = {'lat': lat, 'lon': lon, 'appid': api_key, 'units': 'metric', 'cnt': 24}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        results = []
        for item in data.get('list', []):
            results.append({'timestamp': item.get('dt_txt', ''), 'wind_speed': item.get('wind', {}).get('speed', 2.0), 'humidity': item.get('main', {}).get('humidity', 65), 'temperature': item.get('main', {}).get('temp', 28.0)})
        return results
    except Exception as e:
        logger.error('OWM forecast fetch failed: %s', e)
        return []

def _default_weather() -> dict:
    return {'wind_speed': 2.5, 'wind_deg': 180, 'humidity': 65, 'temperature': 28.0, 'pressure': 1013}