import json
import logging
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
logger = logging.getLogger(__name__)
SEED_DATA_PATH = Path(__file__).parent / 'seed_data.json'
DB_PATH = Path(__file__).parent / 'vayunet_cache.db'

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    with _get_conn() as conn:
        conn.execute("\n            CREATE TABLE IF NOT EXISTS station_readings (\n                station_id TEXT NOT NULL,\n                city TEXT NOT NULL,\n                aqi REAL NOT NULL,\n                category TEXT NOT NULL,\n                dominant_pollutant TEXT NOT NULL,\n                pm25 REAL, pm10 REAL, no2 REAL, o3 REAL,\n                lat REAL, lon REAL,\n                station_name TEXT,\n                ward TEXT,\n                source TEXT NOT NULL DEFAULT 'cache',\n                last_updated TEXT NOT NULL,\n                PRIMARY KEY (station_id, last_updated)\n            )\n        ")
        conn.execute('\n            CREATE TABLE IF NOT EXISTS fetch_log (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                fetched_at TEXT NOT NULL,\n                success INTEGER NOT NULL,\n                source TEXT NOT NULL,\n                city TEXT\n            )\n        ')
        conn.commit()
    logger.info('Cache DB initialized at %s', DB_PATH)

def store_reading(reading: dict) -> None:
    with _get_conn() as conn:
        conn.execute('\n            INSERT OR REPLACE INTO station_readings\n            (station_id, city, aqi, category, dominant_pollutant,\n             pm25, pm10, no2, o3, lat, lon, station_name, ward, source, last_updated)\n            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)\n        ', (reading['station_id'], reading['city'], reading['aqi'], reading['category'], reading['dominant_pollutant'], reading.get('pollutants', {}).get('pm25'), reading.get('pollutants', {}).get('pm10'), reading.get('pollutants', {}).get('no2'), reading.get('pollutants', {}).get('o3'), reading.get('lat'), reading.get('lon'), reading.get('station_name'), reading.get('ward'), reading.get('source', 'cache'), reading['last_updated']))
        conn.commit()

def get_latest_readings(city: Optional[str]=None) -> list[dict]:
    with _get_conn() as conn:
        if city:
            rows = conn.execute('\n                SELECT * FROM station_readings\n                WHERE city = ?\n                AND last_updated = (\n                    SELECT MAX(last_updated) FROM station_readings s2\n                    WHERE s2.station_id = station_readings.station_id\n                )\n                ORDER BY station_id\n            ', (city,)).fetchall()
        else:
            rows = conn.execute('\n                SELECT * FROM station_readings\n                WHERE last_updated = (\n                    SELECT MAX(last_updated) FROM station_readings s2\n                    WHERE s2.station_id = station_readings.station_id\n                )\n                ORDER BY city, station_id\n            ').fetchall()
        if rows:
            return [dict(r) for r in rows]
    logger.warning('No DB cache found, falling back to seed data')
    return _get_seed_readings(city)

def get_last_live_fetch() -> Optional[str]:
    with _get_conn() as conn:
        row = conn.execute('\n            SELECT fetched_at FROM fetch_log\n            WHERE success = 1\n            ORDER BY fetched_at DESC LIMIT 1\n        ').fetchone()
        return row['fetched_at'] if row else None

def log_fetch(success: bool, source: str, city: Optional[str]=None) -> None:
    with _get_conn() as conn:
        conn.execute('INSERT INTO fetch_log (fetched_at, success, source, city) VALUES (?, ?, ?, ?)', (datetime.now(timezone.utc).isoformat(), int(success), source, city))
        conn.commit()

def _get_seed_readings(city: Optional[str]=None) -> list[dict]:
    with open(SEED_DATA_PATH, encoding='utf-8') as f:
        seed = json.load(f)
    from schemas import aqi_to_category
    results = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for station in seed['stations']:
        if city and station['city'] != city:
            continue
        sid = station['station_id']
        history = seed['readings'].get(sid, [])
        if not history:
            continue
        current = next((r for r in history if r['hour_offset'] == 0), history[-1])
        results.append({'station_id': sid, 'station_name': station['station_name'], 'city': station['city'], 'ward': station.get('ward'), 'lat': station['lat'], 'lon': station['lon'], 'aqi': current['aqi'], 'category': aqi_to_category(current['aqi']).value, 'dominant_pollutant': station['dominant_pollutant'], 'pollutants': {'pm25': current.get('pm25'), 'pm10': current.get('pm10'), 'no2': current.get('no2'), 'o3': current.get('o3')}, 'pm25': current.get('pm25'), 'pm10': current.get('pm10'), 'no2': current.get('no2'), 'o3': current.get('o3'), 'source': 'cache', 'last_updated': now_iso})
    return results

def get_historical_readings(station_id: str, hours: int=720) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute('\n            SELECT * FROM station_readings\n            WHERE station_id = ?\n            ORDER BY last_updated DESC\n            LIMIT ?\n        ', (station_id, hours)).fetchall()
        if len(rows) >= 24:
            return [dict(r) for r in rows]
    return _expand_seed_history(station_id)

def _expand_seed_history(station_id: str) -> list[dict]:
    with open(SEED_DATA_PATH, encoding='utf-8') as f:
        seed = json.load(f)
    station = next((s for s in seed['stations'] if s['station_id'] == station_id), None)
    raw = seed['readings'].get(station_id, []) if station else []
    if not raw:
        import random
        import math
        for offset in range(-720, 1):
            base_aqi = 120 + math.sin(offset / 24.0 * math.pi * 2) * 50 + math.sin(offset / (24 * 7.0) * math.pi * 2) * 30
            raw.append({'hour_offset': offset, 'aqi': max(10, base_aqi + random.uniform(-15, 15)), 'pm25': max(5, base_aqi * 0.6 + random.uniform(-5, 5)), 'pm10': max(10, base_aqi * 0.9 + random.uniform(-5, 5)), 'no2': 25, 'o3': 30})
    now = datetime.now(timezone.utc)
    from schemas import aqi_to_category
    result = []
    raw_sorted = sorted(raw, key=lambda x: x['hour_offset'])
    for pt in raw_sorted:
        ts = now.replace(minute=0, second=0, microsecond=0).timestamp() + pt['hour_offset'] * 3600
        result.append({'station_id': station_id, 'aqi': pt['aqi'], 'category': aqi_to_category(pt['aqi']).value, 'pm25': pt.get('pm25'), 'pm10': pt.get('pm10'), 'no2': pt.get('no2'), 'o3': pt.get('o3'), 'wind_speed': pt.get('wind_speed', 2.0), 'humidity': pt.get('humidity', 65), 'last_updated': datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()})
    return result

def get_seed_wards(city: Optional[str]=None) -> list[dict]:
    with open(SEED_DATA_PATH, encoding='utf-8') as f:
        seed = json.load(f)
    wards_data = seed.get('wards', {})
    result = []
    for c, ward_list in wards_data.items():
        if city and c != city:
            continue
        result.extend(ward_list)
    return result