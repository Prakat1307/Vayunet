import math
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

LAND_USE_ZONES = [
    {
        "id": "delhi_okhla_ind",
        "name": "Okhla Industrial Estate Phase I-III",
        "city": "Delhi",
        "zone_type": "industrial",
        "center_lat": 28.5355, "center_lon": 77.2695, "radius_km": 3.5,
        "industrial_prior": 0.85, "traffic_prior": 0.60
    },
    {
        "id": "delhi_wazirpur_ind",
        "name": "Wazirpur & Anand Parbat Industrial Area",
        "city": "Delhi",
        "zone_type": "industrial",
        "center_lat": 28.6985, "center_lon": 77.1650, "radius_km": 3.0,
        "industrial_prior": 0.90, "construction_prior": 0.40
    },
    {
        "id": "delhi_dwarka_const",
        "name": "Dwarka Expressway & Sector 24 Construction Belt",
        "city": "Delhi",
        "zone_type": "construction",
        "center_lat": 28.5921, "center_lon": 77.0460, "radius_km": 4.5,
        "construction_prior": 0.88, "traffic_prior": 0.50
    },
    {
        "id": "delhi_ito_traffic",
        "name": "ITO & Ring Road Arterial Corridor",
        "city": "Delhi",
        "zone_type": "traffic",
        "center_lat": 28.6289, "center_lon": 77.2405, "radius_km": 2.5,
        "traffic_prior": 0.95, "industrial_prior": 0.20
    },
    {
        "id": "ncr_narela_agri",
        "name": "Narela & Bawana Peri-Urban Agricultural Belt",
        "city": "Delhi",
        "zone_type": "agricultural",
        "center_lat": 28.8520, "center_lon": 77.0910, "radius_km": 6.0,
        "burning_prior": 0.90, "industrial_prior": 0.55
    },
    {
        "id": "mumbai_trombay_ind",
        "name": "Trombay & Chembur Industrial Stack Belt",
        "city": "Mumbai",
        "zone_type": "industrial",
        "center_lat": 19.0180, "center_lon": 72.8950, "radius_km": 4.0,
        "industrial_prior": 0.88, "traffic_prior": 0.50
    },
    {
        "id": "mumbai_bkc_traffic",
        "name": "Bandra-Kurla Complex & WEH Corridor",
        "city": "Mumbai",
        "zone_type": "traffic",
        "center_lat": 19.0657, "center_lon": 72.8686, "radius_km": 3.0,
        "traffic_prior": 0.92, "construction_prior": 0.65
    },
    {
        "id": "chennai_manali_ind",
        "name": "Manali & Ennore Petrochemical & Thermal Power Zone",
        "city": "Chennai",
        "zone_type": "industrial",
        "center_lat": 13.1680, "center_lon": 80.2620, "radius_km": 5.0,
        "industrial_prior": 0.92, "traffic_prior": 0.40
    },
    {
        "id": "bengaluru_peenya_ind",
        "name": "Peenya Industrial Area Stage I-IV",
        "city": "Bengaluru",
        "zone_type": "industrial",
        "center_lat": 13.0300, "center_lon": 77.5180, "radius_km": 4.0,
        "industrial_prior": 0.86, "traffic_prior": 0.55
    }
]

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_land_use_zone(lat: float, lon: float) -> Dict[str, Any]:
    matched_zone = None
    min_dist = 999.0
    
    for z in LAND_USE_ZONES:
        dist = _haversine_km(lat, lon, z["center_lat"], z["center_lon"])
        if dist <= z["radius_km"] and dist < min_dist:
            min_dist = dist
            matched_zone = z
            
    if matched_zone:
        return {
            "zone_id": matched_zone["id"],
            "zone_name": matched_zone["name"],
            "zone_type": matched_zone["zone_type"],
            "distance_km": round(min_dist, 2),
            "priors": {
                "industrial": matched_zone.get("industrial_prior", 0.30),
                "traffic": matched_zone.get("traffic_prior", 0.40),
                "construction": matched_zone.get("construction_prior", 0.30),
                "burning": matched_zone.get("burning_prior", 0.20)
            }
        }
        
    return {
        "zone_id": "general_urban",
        "zone_name": "Mixed Urban Commercial / Residential Zone",
        "zone_type": "residential",
        "distance_km": 0.0,
        "priors": {"industrial": 0.25, "traffic": 0.50, "construction": 0.35, "burning": 0.20}
    }
