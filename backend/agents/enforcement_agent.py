import logging
from typing import Optional
from agents.source_attribution_agent import attribute_sources
logger = logging.getLogger(__name__)
ENFORCEMENT_ACTIONS = {'traffic': ['Deploy traffic wardens at identified congestion hotspots', 'Implement odd-even vehicle restrictions in this zone', 'Conduct roadside emission tests on heavy goods vehicles', 'Install vehicle speed management on high-emission corridors'], 'industrial': ['Conduct surprise stack-emission inspections at flagged industrial units', 'Issue Temporary Closure Notices to non-compliant units', 'Review and revoke emission permits if violations confirmed', 'Install continuous emission monitoring systems (CEMS)'], 'construction': ['Issue mandatory water-sprinkling orders for flagged construction sites', 'Inspect anti-smog net and tarpaulin coverage compliance', 'Issue stop-work notices for uncovered construction material stockpiles', 'Require dust-suppression record submission weekly'], 'burning': ['Deploy patrol teams to GPS-flagged burning locations', 'Issue penalties under CPCB National Ambient Air Quality norms', 'Coordinate with revenue dept for stubble management alternatives', 'Set up rapid-response teams for waste-fire extinguishment'], 'residential': ['Launch clean-fuel subsidy programme in high-density residential wards', 'Conduct awareness campaign in local schools and RWAs', 'Monitor biomass-burning compliance at community level', 'Distribute improved cookstoves to low-income households']}
PRIORITY_THRESHOLDS = {'critical': 300, 'high': 200, 'medium': 100, 'low': 50}

def _priority_from_aqi(aqi: float) -> str:
    if aqi > 300:
        return 'critical'
    if aqi > 200:
        return 'high'
    if aqi > 100:
        return 'medium'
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
        items.append({'station_id': station.get('station_id'), 'station_name': station.get('station_name', station.get('station_id')), 'city': station.get('city'), 'ward': station.get('ward'), 'lat': station.get('lat'), 'lon': station.get('lon'), 'aqi': round(aqi, 1), 'priority': priority, 'score': score, 'sources': sources[:3], 'recommended_actions': actions[:3], 'evidence_note': f"AQI {round(aqi)} ({station.get('category', 'Unknown')}) — Primary source: {top_source['description']} ({top_source['confidence']}% confidence from pollutant signature)"})
    priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    items.sort(key=lambda x: (priority_order.get(x['priority'], 9), -x['score']))
    return items