"""
Construction Permit & Active Site Registry for VayuNet
Tracks geofenced active construction permits, dust mitigation compliance, and site risk categories.
"""

import math
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

ACTIVE_CONSTRUCTION_PERMITS = [
    {
        "permit_id": "DEL-CNST-2026-8891",
        "project_name": "Rapid Rail Transit (RRTS) Elevated Corridor",
        "city": "Delhi",
        "ward": "Anand Vihar",
        "lat": 28.6508, "lon": 77.3152,
        "dust_risk": "HIGH",
        "area_sqm": 45000,
        "anti_smog_guns": 4,
        "water_sprinkling_status": "NON_COMPLIANT",
        "permit_expiry": "2026-12-31"
    },
    {
        "permit_id": "DEL-CNST-2026-4102",
        "project_name": "Commercial Complex Expansion Sector 24",
        "city": "Delhi",
        "ward": "Dwarka",
        "lat": 28.5890, "lon": 77.0420,
        "dust_risk": "CRITICAL",
        "area_sqm": 82000,
        "anti_smog_guns": 2,
        "water_sprinkling_status": "PARTIAL",
        "permit_expiry": "2027-03-15"
    },
    {
        "permit_id": "DEL-CNST-2026-1044",
        "project_name": "Metro Line Extension Phase IV",
        "city": "Delhi",
        "ward": "Punjabi Bagh",
        "lat": 28.6740, "lon": 77.1310,
        "dust_risk": "HIGH",
        "area_sqm": 35000,
        "anti_smog_guns": 3,
        "water_sprinkling_status": "COMPLIANT",
        "permit_expiry": "2026-11-30"
    },
    {
        "permit_id": "MUM-CNST-2026-3390",
        "project_name": "Coastal Road Flyover Section 3B",
        "city": "Mumbai",
        "ward": "Worli",
        "lat": 19.0120, "lon": 72.8180,
        "dust_risk": "CRITICAL",
        "area_sqm": 60000,
        "anti_smog_guns": 6,
        "water_sprinkling_status": "NON_COMPLIANT",
        "permit_expiry": "2027-06-30"
    },
    {
        "permit_id": "CHE-CNST-2026-7712",
        "project_name": "CMRL Metro Corridor Line 3",
        "city": "Chennai",
        "ward": "Adyar",
        "lat": 13.0060, "lon": 80.2570,
        "dust_risk": "MEDIUM",
        "area_sqm": 28000,
        "anti_smog_guns": 2,
        "water_sprinkling_status": "COMPLIANT",
        "permit_expiry": "2026-10-15"
    }
]

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_nearby_construction_sites(lat: float, lon: float, radius_km: float = 4.0) -> List[Dict[str, Any]]:
    """Returns active construction sites within radius_km with distance metrics."""
    nearby = []
    for site in ACTIVE_CONSTRUCTION_PERMITS:
        dist = _haversine_km(lat, lon, site["lat"], site["lon"])
        if dist <= radius_km:
            site_copy = dict(site)
            site_copy["distance_km"] = round(dist, 2)
            nearby.append(site_copy)
            
    return sorted(nearby, key=lambda x: x["distance_km"])
