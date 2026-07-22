"""
Industrial Stack & CEMS Monitoring Module for VayuNet
Tracks geofenced industrial stacks, Continuous Emission Monitoring System (CEMS) telemetry, and compliance status.
"""

import math
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

INDUSTRIAL_STACK_CEMS = [
    {
        "stack_id": "DEL-IND-CEMS-01",
        "plant_name": "Badarpur Power Plant Stack Reserve (Substation Zone)",
        "city": "Delhi",
        "ward": "Badarpur",
        "lat": 28.5080, "lon": 77.3020,
        "stack_height_m": 120,
        "cems_so2_ppm": 45.2,
        "cems_nox_ppm": 88.5,
        "cems_pm10_mg_m3": 115.0,
        "compliance_status": "EXCEEDED",
        "primary_fuel": "Coal / Heavy Fuel Oil"
    },
    {
        "stack_id": "DEL-IND-CEMS-04",
        "plant_name": "Wazirpur Metal Finishing Stack Cluster",
        "city": "Delhi",
        "ward": "Wazirpur",
        "lat": 28.6970, "lon": 77.1680,
        "stack_height_m": 45,
        "cems_so2_ppm": 28.0,
        "cems_nox_ppm": 64.0,
        "cems_pm10_mg_m3": 92.0,
        "compliance_status": "WARNING",
        "primary_fuel": "Furnace Oil"
    },
    {
        "stack_id": "MUM-IND-CEMS-08",
        "plant_name": "Trombay Thermal Power Station Stack #3",
        "city": "Mumbai",
        "ward": "Chembur",
        "lat": 19.0080, "lon": 72.8980,
        "stack_height_m": 180,
        "cems_so2_ppm": 52.0,
        "cems_nox_ppm": 95.0,
        "cems_pm10_mg_m3": 108.0,
        "compliance_status": "EXCEEDED",
        "primary_fuel": "Coal / Low Sulphur Fuel"
    },
    {
        "stack_id": "CHE-IND-CEMS-12",
        "plant_name": "Ennore Thermal Station Main Boiler Stack",
        "city": "Chennai",
        "ward": "Ennore",
        "lat": 13.2010, "lon": 80.3180,
        "stack_height_m": 150,
        "cems_so2_ppm": 68.0,
        "cems_nox_ppm": 110.0,
        "cems_pm10_mg_m3": 140.0,
        "compliance_status": "CRITICAL_VIOLATION",
        "primary_fuel": "Coal"
    }
]

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_nearby_industrial_stacks(lat: float, lon: float, radius_km: float = 5.0) -> List[Dict[str, Any]]:
    """Returns industrial stack CEMS data within radius_km with distance metrics."""
    nearby = []
    for stack in INDUSTRIAL_STACK_CEMS:
        dist = _haversine_km(lat, lon, stack["lat"], stack["lon"])
        if dist <= radius_km:
            stack_copy = dict(stack)
            stack_copy["distance_km"] = round(dist, 2)
            nearby.append(stack_copy)
            
    return sorted(nearby, key=lambda x: x["distance_km"])
