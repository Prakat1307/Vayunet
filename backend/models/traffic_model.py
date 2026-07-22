import math
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

HOURLY_TRAFFIC_PATTERN = [
    0.15, 0.10, 0.08, 0.07, 0.12, 0.35,
    0.65, 0.88, 0.98, 0.85, 0.70, 0.65,
    0.60, 0.62, 0.65, 0.72, 0.82, 0.95,
    0.92, 0.80, 0.60, 0.45, 0.30, 0.20
]

CITY_TRAFFIC_MULTIPLIERS = {
    "Delhi": 1.25,
    "Mumbai": 1.30,
    "Bengaluru": 1.35,
    "Kolkata": 1.10,
    "Chennai": 1.05,
    "Hyderabad": 1.12,
    "Ahmedabad": 1.00,
    "Pune": 1.15
}

def get_traffic_index(city: str, dt: datetime = None) -> float:
    if dt is None:
        dt = datetime.now(timezone.utc)
    
    hour = dt.hour
    day_of_week = dt.weekday()
    
    base_factor = HOURLY_TRAFFIC_PATTERN[hour]
    
    weekend_factor = 1.0
    if day_of_week == 5:
        weekend_factor = 0.85
    elif day_of_week == 6:
        weekend_factor = 0.65
        
    city_factor = CITY_TRAFFIC_MULTIPLIERS.get(city, 1.0)
    
    score = base_factor * weekend_factor * city_factor * 85.0
    return round(max(5.0, min(100.0, score)), 1)

def get_traffic_forecast(city: str, horizon_hours: int = 72, start_dt: datetime = None) -> List[Dict[str, Any]]:
    if start_dt is None:
        start_dt = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        
    forecast = []
    for i in range(horizon_hours):
        target_dt = start_dt + timedelta(hours=i)
        t_index = get_traffic_index(city, target_dt)
        no2_impact = round(t_index * 0.45 + 10.0, 1)
        
        forecast.append({
            "timestamp": target_dt.isoformat(),
            "traffic_index": t_index,
            "no2_emission_impact": no2_impact,
            "congestion_level": "HEAVY" if t_index > 75 else ("MODERATE" if t_index > 45 else "LIGHT")
        })
        
    return forecast
