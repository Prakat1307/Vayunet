import logging
from typing import Dict, List, Any, Optional
from ingestion.satellite_client import get_thermal_anomalies
from models.land_use import get_land_use_zone
from models.construction_registry import get_nearby_construction_sites
from models.industrial_cems import get_nearby_industrial_stacks

logger = logging.getLogger(__name__)

def attribute_sources(station: dict) -> list[dict]:
    pollutants = station.get('pollutants') or {}
    pm25 = float(pollutants.get('pm25') or station.get('pm25') or 0)
    pm10 = float(pollutants.get('pm10') or station.get('pm10') or 0)
    no2 = float(pollutants.get('no2') or station.get('no2') or 0)
    o3 = float(pollutants.get('o3') or station.get('o3') or 0)
    aqi = float(station.get('aqi', 0))
    lat = float(station.get('lat') or 0)
    lon = float(station.get('lon') or 0)
    
    land_use = get_land_use_zone(lat, lon) if lat and lon else {"zone_type": "residential", "priors": {}}
    priors = land_use.get("priors", {})
    
    construction_sites = get_nearby_construction_sites(lat, lon, radius_km=4.0) if lat and lon else []
    industrial_stacks = get_nearby_industrial_stacks(lat, lon, radius_km=5.0) if lat and lon else []
    satellite_data = get_thermal_anomalies(lat, lon, radius_km=10.0) if lat and lon else {"anomalies_found": 0, "incidents": []}
    
    sources = []
    
    traffic_conf = 0.0
    if no2 > 30:
        traffic_conf += min(45.0, no2 * 1.1)
    if pm10 > 0 and pm25 / pm10 > 0.6:
        traffic_conf += 25.0
    traffic_conf += (priors.get("traffic", 0.40) * 20.0)
    
    if traffic_conf > 15.0:
        evidence = f"NO₂ level {no2} µg/m³"
        if priors.get("traffic", 0) > 0.7:
            evidence += f" + High-density arterial corridor ({land_use.get('zone_name', 'Corridor')})"
        sources.append({
            'type': 'traffic',
            'description': 'Road traffic & vehicle exhaust emissions',
            'icon': '🚗',
            'confidence': round(min(96.0, 20.0 + traffic_conf), 1),
            'evidence_note': evidence
        })
        
    industrial_conf = 0.0
    if pm10 > 80:
        industrial_conf += min(35.0, (pm10 - 80) * 0.4)
    if pm10 > 0 and pm25 > 0 and (pm25 / pm10 < 0.45):
        industrial_conf += 25.0
    industrial_conf += (priors.get("industrial", 0.30) * 25.0)
    
    stack_evidence = ""
    if industrial_stacks:
        top_stack = industrial_stacks[0]
        industrial_conf += 35.0
        stack_evidence = f"Flagged Stack CEMS ({top_stack['plant_name']}, {top_stack['distance_km']}km away, PM10 {top_stack['cems_pm10_mg_m3']}mg/m³)"
        
    if industrial_conf > 15.0:
        desc = 'Industrial stack & manufacturing emissions'
        if stack_evidence:
            desc += f" — {stack_evidence}"
        sources.append({
            'type': 'industrial',
            'description': desc,
            'icon': '🏭',
            'confidence': round(min(98.0, 15.0 + industrial_conf), 1),
            'cems_flag': bool(industrial_stacks),
            'nearest_stack': industrial_stacks[0] if industrial_stacks else None
        })

    construction_conf = 0.0
    if pm10 > 120:
        construction_conf += min(40.0, (pm10 - 120) * 0.35)
    if pm10 > 0 and pm25 > 0 and (pm10 > pm25 * 2.5):
        construction_conf += 25.0
    construction_conf += (priors.get("construction", 0.30) * 20.0)
    
    site_evidence = ""
    if construction_sites:
        top_site = construction_sites[0]
        construction_conf += 30.0
        site_evidence = f"Permit #{top_site['permit_id']} ({top_site['project_name']}, {top_site['distance_km']}km, {top_site['water_sprinkling_status']})"
        
    if construction_conf > 15.0:
        desc = 'Construction site dust & unpaved road suspension'
        if site_evidence:
            desc += f" — {site_evidence}"
        sources.append({
            'type': 'construction',
            'description': desc,
            'icon': '🏗️',
            'confidence': round(min(95.0, 15.0 + construction_conf), 1),
            'permit_flag': bool(construction_sites),
            'nearest_site': construction_sites[0] if construction_sites else None
        })

    burning_conf = 0.0
    if pm25 > 80:
        burning_conf += min(35.0, (pm25 - 80) * 0.5)
    if o3 > 40:
        burning_conf += 15.0
    if aqi > 250:
        burning_conf += 20.0
        
    sat_evidence = False
    sat_details = ""
    if satellite_data.get("anomalies_found", 0) > 0:
        top_inc = satellite_data["incidents"][0]
        burning_conf = 99.0
        sat_evidence = True
        sat_details = f"Confirmed by {satellite_data.get('sensor','VIIRS')} Satellite ({top_inc['brightness_temp_k']}K, {top_inc['frp_megawatts']}MW FRP, {top_inc['distance_km']}km)"

    if burning_conf > 15.0:
        desc = 'Agricultural stubble / municipal waste burning'
        if sat_evidence:
            desc += f" — {sat_details}"
        sources.append({
            'type': 'burning',
            'description': desc,
            'icon': '🔥',
            'confidence': round(min(99.0, 15.0 + burning_conf), 1),
            'satellite_confirmed': sat_evidence,
            'thermal_incident': satellite_data["incidents"][0] if sat_evidence else None
        })

    if pm25 > 40 and industrial_conf < 20 and burning_conf < 20:
        residential_conf = min(75.0, 20.0 + pm25 * 0.4)
        sources.append({
            'type': 'residential',
            'description': 'Residential biomass cooking & space heating',
            'icon': '🏠',
            'confidence': round(residential_conf, 1)
        })

    if not sources and aqi > 50:
        sources.append({
            'type': 'traffic',
            'description': 'Road traffic & vehicle emissions',
            'icon': '🚗',
            'confidence': 45.0
        })

    return sorted(sources, key=lambda x: x['confidence'], reverse=True)