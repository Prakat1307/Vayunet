import logging
from typing import Optional, List, Dict, Any
from agents.source_attribution_agent import attribute_sources
from models.land_use import get_land_use_zone

logger = logging.getLogger(__name__)

ENFORCEMENT_ACTIONS = {
    'traffic': [
        'Deploy traffic wardens at identified congestion corridors',
        'Implement odd-even vehicle restrictions in this zone',
        'Conduct roadside emission tests on heavy goods vehicles',
        'Install vehicle speed management on high-emission corridors'
    ],
    'industrial': [
        'Conduct surprise stack-emission inspections at flagged CEMS industrial units',
        'Issue Temporary Closure Notices to non-compliant stack units',
        'Review and revoke emission permits if violations confirmed',
        'Inspect continuous emission monitoring systems (CEMS) telemetry'
    ],
    'construction': [
        'Issue mandatory water-sprinkling orders for flagged construction permits',
        'Inspect anti-smog net and tarpaulin coverage compliance at site',
        'Issue stop-work notices for uncovered construction material stockpiles',
        'Require dust-suppression record submission weekly'
    ],
    'burning': [
        'Deploy patrol teams to GPS / VIIRS satellite thermal flagged burning locations',
        'Issue penalties under CPCB National Ambient Air Quality norms',
        'Coordinate with revenue dept for stubble management alternatives',
        'Set up rapid-response teams for waste-fire extinguishment'
    ],
    'residential': [
        'Launch clean-fuel subsidy programme in high-density residential wards',
        'Conduct awareness campaign in local schools and RWAs',
        'Monitor biomass-burning compliance at community level',
        'Distribute improved cookstoves to low-income households'
    ]
}

def _priority_from_aqi(aqi: float) -> str:
    if aqi > 300: return 'critical'
    if aqi > 200: return 'high'
    if aqi > 100: return 'medium'
    return 'low'

def _composite_score(aqi: float, top_confidence: float) -> float:
    aqi_factor = min(aqi / 300.0, 1.0)
    conf_factor = top_confidence / 100.0
    return round(aqi_factor * conf_factor * 100, 1)

def generate_enforcement_list(stations: list[dict]) -> list[dict]:
    items = []
    for station in stations:
        aqi = float(station.get('aqi', 0))
        if aqi < 100:
            continue
            
        sources = attribute_sources(station)
        if not sources:
            continue
            
        top_source = sources[0]
        priority = _priority_from_aqi(aqi)
        score = _composite_score(aqi, top_source['confidence'])
        actions = ENFORCEMENT_ACTIONS.get(top_source['type'], ENFORCEMENT_ACTIONS['traffic'])
        
        lat = float(station.get('lat', 0))
        lon = float(station.get('lon', 0))
        land_use = get_land_use_zone(lat, lon) if lat and lon else {}
        
        evidence_str = f"AQI {round(aqi)} ({station.get('category', 'Unknown')}) — {top_source['description']} ({top_source['confidence']}% confidence)."
        if land_use.get("zone_name"):
            evidence_str += f" GIS Zone: {land_use['zone_name']}."
            
        items.append({
            'station_id': station.get('station_id'),
            'station_name': station.get('station_name', station.get('station_id')),
            'city': station.get('city'),
            'ward': station.get('ward'),
            'lat': station.get('lat'),
            'lon': station.get('lon'),
            'aqi': round(aqi, 1),
            'priority': priority,
            'score': score,
            'land_use_zone': land_use.get("zone_name", "General Urban"),
            'sources': sources[:3],
            'recommended_actions': actions[:3],
            'evidence_note': evidence_str
        })
        
    priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    items.sort(key=lambda x: (priority_order.get(x['priority'], 9), -x['score']))
    return items