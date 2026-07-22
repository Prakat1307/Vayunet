import logging
from datetime import datetime, timezone
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

SEASONAL_EVENTS = [
    {
        "id": "stubble_burning",
        "name": "Stubble & Crop Residue Burning",
        "region": ["Delhi", "NCR", "Punjab", "Haryana"],
        "start_month": 10, "start_day": 15,
        "end_month": 11, "end_day": 30,
        "pm25_multiplier": 1.75,
        "pm10_multiplier": 1.45,
        "description": "Post-harvest agricultural burning in Indo-Gangetic plains",
        "icon": "🌾🔥",
        "severity": "CRITICAL"
    },
    {
        "id": "winter_inversion",
        "name": "Winter Thermal Inversion & Low Boundary Layer",
        "region": ["Delhi", "Kolkata", "Ahmedabad", "Pune", "NCR"],
        "start_month": 11, "start_day": 15,
        "end_month": 2, "end_day": 15,
        "pm25_multiplier": 1.40,
        "pm10_multiplier": 1.30,
        "description": "Trapping of particulate matter under shallow mixing depth",
        "icon": "🌫️🥶",
        "severity": "HIGH"
    },
    {
        "id": "dust_storms",
        "name": "Pre-Monsoon Dust & Construction Drift",
        "region": ["Delhi", "Ahmedabad", "Mumbai"],
        "start_month": 4, "start_day": 1,
        "end_month": 6, "end_day": 15,
        "pm25_multiplier": 1.15,
        "pm10_multiplier": 1.80,
        "description": "Thar desert dust transport & high wind dust suspension",
        "icon": "🏜️💨",
        "severity": "MEDIUM"
    },
    {
        "id": "monsoon_washout",
        "name": "Monsoon Wet Deposition",
        "region": ["Delhi", "Mumbai", "Chennai", "Bengaluru", "Kolkata", "Hyderabad", "Ahmedabad", "Pune"],
        "start_month": 7, "start_day": 1,
        "end_month": 9, "end_day": 15,
        "pm25_multiplier": 0.55,
        "pm10_multiplier": 0.50,
        "description": "Precipitation scavenging scrubbing atmospheric particulate matter",
        "icon": "🌧️🌱",
        "severity": "LOW"
    }
]

def get_active_seasonal_events(city: str, dt: datetime = None) -> List[Dict[str, Any]]:
    if dt is None:
        dt = datetime.now(timezone.utc)
    
    month, day = dt.month, dt.day
    active = []
    
    for event in SEASONAL_EVENTS:
        city_match = any(c.lower() in city.lower() for c in event["region"])
        if not city_match:
            continue
        
        s_m, s_d = event["start_month"], event["start_day"]
        e_m, e_d = event["end_month"], event["end_day"]
        
        is_active = False
        if s_m <= e_m:
            if (month > s_m or (month == s_m and day >= s_d)) and \
               (month < e_m or (month == e_m and day <= e_d)):
                is_active = True
        else:
            if (month > s_m or (month == s_m and day >= s_d)) or \
               (month < e_m or (month == e_m and day <= e_d)):
                is_active = True
                
        if is_active:
            active.append(event)
            
    return active

def get_seasonal_multiplier(city: str, dt: datetime = None) -> float:
    active_events = get_active_seasonal_events(city, dt)
    if not active_events:
        return 1.0
    
    mult = 1.0
    for ev in active_events:
        mult *= ev["pm25_multiplier"]
    
    return round(max(0.4, min(2.5, mult)), 2)
