import os
import math
import requests
import logging
from typing import Dict, Any, List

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

def _get_pasquill_stability_class(speed_ms: float) -> tuple[str, float]:
    if speed_ms < 2.0:
        return ("A (Extremely Unstable)", 0.22)
    elif speed_ms < 3.0:
        return ("B (Moderately Unstable)", 0.16)
    elif speed_ms < 5.0:
        return ("C (Slightly Unstable)", 0.11)
    elif speed_ms < 6.0:
        return ("D (Neutral)", 0.08)
    else:
        return ("E (Slightly Stable)", 0.06)

def generate_dispersion_plume(lat: float, lon: float, aqi: float) -> Dict[str, Any]:
    wind = _get_wind_data(lat, lon)
    speed_ms = wind.get('speed', 3.5)
    wind_dir_deg = wind.get('deg', 120)
    
    plume_dir_deg = (wind_dir_deg + 180) % 360
    
    stability_class, sy_coeff = _get_pasquill_stability_class(speed_ms)
    
    max_length_km = max(2.5, (aqi / 40.0) * (speed_ms / 2.5))
    km_to_deg = 1.0 / 111.0
    angle_rad = math.radians(plume_dir_deg)
    
    features = []
    
    zones = [
        {"name": "Core Impact Zone", "scale": 0.4, "alpha": 0.6, "aqi_ratio": 1.0},
        {"name": "Secondary Dispersion", "scale": 0.75, "alpha": 0.4, "aqi_ratio": 0.65},
        {"name": "Fringe Plume Boundary", "scale": 1.0, "alpha": 0.2, "aqi_ratio": 0.35}
    ]
    
    for zone in zones:
        base_length_km = max_length_km * zone["scale"]
        base_width_km = max(0.8, base_length_km * sy_coeff * 2.5)
        
        length_deg = base_length_km * km_to_deg
        width_deg = base_width_km * km_to_deg
        
        points = []
        for i in range(0, 360, 15):
            rad = math.radians(i)
            x_prime = (width_deg / 2.0) * math.cos(rad)
            y_prime = (length_deg / 2.0) * math.sin(rad) + (length_deg / 2.0)
            
            x_rot = x_prime * math.cos(-angle_rad) - y_prime * math.sin(-angle_rad)
            y_rot = x_prime * math.sin(-angle_rad) + y_prime * math.cos(-angle_rad)
            
            p_lon = lon + x_rot / math.cos(math.radians(lat))
            p_lat = lat + y_rot
            points.append([round(p_lon, 5), round(p_lat, 5)])
            
        points.append(points[0])
        
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [points]
            },
            "properties": {
                "zone_name": zone["name"],
                "estimated_aqi": round(aqi * zone["aqi_ratio"], 1),
                "source_aqi": aqi,
                "wind_speed": speed_ms,
                "wind_dir": wind_dir_deg,
                "stability_class": stability_class,
                "downwind_reach_km": round(base_length_km, 2)
            }
        })
        
    return {
        "type": "FeatureCollection",
        "stability_class": stability_class,
        "wind_speed_ms": speed_ms,
        "wind_direction_deg": wind_dir_deg,
        "features": features
    }