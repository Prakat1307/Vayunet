import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import requests
logger = logging.getLogger(__name__)
OPENAQ_BASE = 'https://api.openaq.org/v3'
TIMEOUT = 12
LOCATION_CONFIG = {'delhi_anand_vihar': {'location_id': 8188, 'city': 'Delhi'}, 'delhi_rohini': {'location_id': 8113, 'city': 'Delhi'}, 'mumbai_bandra': {'location_id': 9480, 'city': 'Mumbai'}, 'chennai_manali': {'location_id': 8563, 'city': 'Chennai'}, 'chennai_alandur': {'location_id': 8562, 'city': 'Chennai'}}

def fetch_historical(station_id: str, days: int=30) -> list[dict]:
    api_key = os.environ.get('OPENAQ_API_KEY', '')
    if not api_key:
        logger.warning('OPENAQ_API_KEY not set — returning empty history')
        return []
    config = LOCATION_CONFIG.get(station_id)
    if not config:
        logger.info('No OpenAQ location config for %s', station_id)
        return []
    location_id = config['location_id']
    now = datetime.now(timezone.utc)
    date_from = (now - timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')
    date_to = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    url = f'{OPENAQ_BASE}/locations/{location_id}/measurements'
    headers = {'X-API-Key': api_key}
    params = {'date_from': date_from, 'date_to': date_to, 'limit': days * 24 * 4}
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        results_raw = data.get('results', [])
        hourly: dict[str, dict] = {}
        for m in results_raw:
            ts = m.get('date', {}).get('utc', '')
            if not ts:
                continue
            hour_key = ts[:13] + ':00:00Z'
            if hour_key not in hourly:
                hourly[hour_key] = {'timestamp': hour_key}
            param = m.get('parameter', '').lower()
            value = m.get('value')
            if value is not None and value >= 0:
                hourly[hour_key][param] = round(float(value), 2)
        readings = list(hourly.values())
        logger.info('OpenAQ returned %d hourly records for %s', len(readings), station_id)
        return readings
    except requests.RequestException as e:
        logger.error('OpenAQ fetch failed for %s: %s', station_id, e)
        return []
    except Exception as e:
        logger.error('OpenAQ parse error for %s: %s', station_id, e)
        return []