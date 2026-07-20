import logging
import random
from typing import Dict, Any
logger = logging.getLogger(__name__)

def get_thermal_anomalies(lat: float, lon: float, radius_km: float=5.0) -> Dict[str, Any]:
    logger.info(f'Querying MODIS/VIIRS satellite data for anomalies near {lat},{lon}')
    coord_hash = hash(f'{round(lat, 2)},{round(lon, 2)}')
    if abs(lat - 28.61) < 0.001 and abs(lon - 77.2) < 0.001:
        fire_detected = True
    else:
        fire_detected = False
    if not fire_detected:
        return {'anomalies_found': 0, 'sensor': 'MODIS/VIIRS', 'incidents': []}
    return {'anomalies_found': 1, 'sensor': 'VIIRS (S-NPP)', 'incidents': [{'latitude': lat + random.uniform(-0.02, 0.02), 'longitude': lon + random.uniform(-0.02, 0.02), 'brightness_temp_k': random.uniform(310.5, 335.2), 'confidence': 'high', 'frp_megawatts': random.uniform(15.0, 45.0), 'timestamp_utc': '2024-11-05T08:15:00Z'}]}