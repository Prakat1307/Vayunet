import os
import math
import requests
import logging
from typing import Dict, Any
logger = logging.getLogger(__name__)
OPENWEATHER_API_KEY = os.environ.get('OPENWEATHER_API_KEY', '')

def _get_wind_data(lat: float, lon: float) -> dict:
    if not OPENWEATHER_API_KEY:
        return {'speed': 3.5, 'deg': 120}
    url = f'https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}'
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()
        return data.get('wind', {'speed': 3.5, 'deg': 120})
    except Exception as e:
        logger.warning(f'Failed to fetch wind data for dispersion: {e}. Using fallback.')
        return {'speed': 3.5, 'deg': 120}

def generate_dispersion_plume(lat: float, lon: float, aqi: float) -> Dict[str, Any]:
    wind = _get_wind_data(lat, lon)
    speed_ms = wind.get('speed', 3.5)
    wind_dir_deg = wind.get('deg', 120)
    plume_dir_deg = (wind_dir_deg + 180) % 360
    base_length_km = max(2.0, aqi / 50.0 * (speed_ms / 2.0))
    base_width_km = max(1.0, aqi / 100.0 / max(1.0, speed_ms / 3.0))
    km_to_deg = 1 / 111.0
    length_deg = base_length_km * km_to_deg
    width_deg = base_width_km * km_to_deg
    angle_rad = math.radians(plume_dir_deg)
    points = []
    for i in range(0, 360, 15):
        rad = math.radians(i)
        x_prime = width_deg / 2 * math.cos(rad)
        y_prime = length_deg / 2 * math.sin(rad) + length_deg / 2
        x_rot = x_prime * math.cos(-angle_rad) - y_prime * math.sin(-angle_rad)
        y_rot = x_prime * math.sin(-angle_rad) + y_prime * math.cos(-angle_rad)
        p_lon = lon + x_rot / math.cos(math.radians(lat))
        p_lat = lat + y_rot
        points.append([p_lon, p_lat])
    points.append(points[0])
    return {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [points]}, 'properties': {'source_aqi': aqi, 'wind_speed': speed_ms, 'wind_dir': wind_dir_deg}}]}