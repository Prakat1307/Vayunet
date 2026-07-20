import logging
from typing import Optional
from ingestion.satellite_client import get_thermal_anomalies
logger = logging.getLogger(__name__)
SOURCE_PROFILES = {'traffic': {'description': 'Road traffic & vehicle emissions', 'primary_pollutants': ['no2', 'pm25'], 'indicators': {'no2_threshold': 30.0, 'pm25_to_pm10': 0.7}, 'icon': '🚗'}, 'industrial': {'description': 'Industrial stack emissions', 'primary_pollutants': ['so2', 'pm10', 'no2'], 'indicators': {'pm10_threshold': 80.0, 'pm25_to_pm10': 0.4}, 'icon': '🏭'}, 'construction': {'description': 'Construction site dust', 'primary_pollutants': ['pm10'], 'indicators': {'pm10_threshold': 120.0, 'pm10_dominant': True}, 'icon': '🏗️'}, 'burning': {'description': 'Waste/stubble burning', 'primary_pollutants': ['pm25', 'co'], 'indicators': {'pm25_threshold': 80.0, 'aqi_threshold': 250.0}, 'icon': '🔥'}, 'residential': {'description': 'Residential cooking/heating', 'primary_pollutants': ['pm25'], 'indicators': {'pm25_threshold': 50.0, 'diurnal_pattern': True}, 'icon': '🏠'}}

def attribute_sources(station: dict) -> list[dict]:
    pollutants = station.get('pollutants') or {}
    pm25 = float(pollutants.get('pm25') or station.get('pm25') or 0)
    pm10 = float(pollutants.get('pm10') or station.get('pm10') or 0)
    no2 = float(pollutants.get('no2') or station.get('no2') or 0)
    o3 = float(pollutants.get('o3') or station.get('o3') or 0)
    aqi = float(station.get('aqi', 0))
    sources = []
    traffic_conf = 0.0
    if no2 > 30:
        traffic_conf += min(50.0, no2 * 1.2)
    if pm10 > 0 and pm25 / pm10 > 0.6:
        traffic_conf += 25.0
    if traffic_conf > 0:
        sources.append({'type': 'traffic', 'description': 'Road traffic & vehicle emissions', 'icon': '🚗', 'confidence': round(min(95, 30 + traffic_conf), 1)})
    industrial_conf = 0.0
    if pm10 > 80:
        industrial_conf += min(40.0, (pm10 - 80) * 0.5)
    if pm10 > 0 and pm25 > 0 and (pm25 / pm10 < 0.45):
        industrial_conf += 20.0
    if industrial_conf > 0:
        sources.append({'type': 'industrial', 'description': 'Industrial stack emissions', 'icon': '🏭', 'confidence': round(min(92, 25 + industrial_conf), 1)})
    construction_conf = 0.0
    if pm10 > 120:
        construction_conf += min(45.0, (pm10 - 120) * 0.4)
    if pm10 > 0 and pm25 > 0 and (pm10 > pm25 * 2.8):
        construction_conf += 20.0
    if construction_conf > 0:
        sources.append({'type': 'construction', 'description': 'Construction site dust', 'icon': '🏗️', 'confidence': round(min(88, 20 + construction_conf), 1)})
    burning_conf = 0.0
    if pm25 > 80:
        burning_conf += min(40.0, (pm25 - 80) * 0.6)
    if o3 > 40:
        burning_conf += 15.0
    if aqi > 250:
        burning_conf += 20.0
    satellite_evidence = False
    if pm25 > 100:
        lat = float(station.get('lat') or 0)
        lon = float(station.get('lon') or 0)
        if lat and lon:
            anomalies = get_thermal_anomalies(lat, lon)
            if anomalies['anomalies_found'] > 0:
                burning_conf = 99.0
                satellite_evidence = True
    if burning_conf > 0:
        desc = 'Waste/stubble burning'
        if satellite_evidence:
            desc += ' (Confirmed by MODIS/VIIRS Satellite)'
        sources.append({'type': 'burning', 'description': desc, 'icon': '🔥', 'confidence': round(min(99, 15 + burning_conf), 1)})
    if pm25 > 40 and industrial_conf < 15 and (burning_conf < 15):
        residential_conf = min(70.0, 20 + pm25 * 0.4)
        sources.append({'type': 'residential', 'description': 'Residential cooking/heating', 'icon': '🏠', 'confidence': round(residential_conf, 1)})
    if not sources and aqi > 50:
        sources.append({'type': 'traffic', 'description': 'Road traffic & vehicle emissions', 'icon': '🚗', 'confidence': 45.0})
    return sorted(sources, key=lambda x: x['confidence'], reverse=True)