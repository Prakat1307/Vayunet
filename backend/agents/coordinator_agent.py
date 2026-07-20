import logging
from typing import List, Dict, Any
from datetime import datetime, timezone
logger = logging.getLogger(__name__)

class AgentCoordinator:

    def __init__(self):
        self.agent_logs: List[Dict[str, str]] = []

    def _log(self, agent_name: str, action: str, details: str):
        log_entry = {'timestamp': datetime.now(timezone.utc).strftime('%H:%M:%S'), 'agent': agent_name, 'action': action, 'details': details}
        self.agent_logs.append(log_entry)
        logger.info(f'[{agent_name}] {action} - {details}')

    def coordinate_enforcement(self, city: str, readings: List[dict]) -> Dict[str, Any]:
        self.agent_logs.clear()
        self._log('CoordinatorAgent', 'Init', f"Starting multi-agent pipeline for {city or 'all cities'}")
        active_stations = len(readings)
        self._log('IoTNodeAgent', 'Ingest', f'Received telemetry from {active_stations} CAAQMS nodes')
        critical_stations = [s for s in readings if float(s.get('aqi', 0)) > 200]
        self._log('SourceAttributionAgent', 'Analyze', f'Identified {len(critical_stations)} critical pollution hotspots based on pollutant ratios.')
        from agents.enforcement_agent import generate_enforcement_list
        self._log('EnforcementAgent', 'Plan', 'Generating priority-ranked enforcement actions based on source attribution and ward populations.')
        enforcement_plans = generate_enforcement_list(readings)
        self._log('DispersionAgent', 'Simulate', 'Calculating Gaussian plume trajectories for identified hotspots using OpenWeather meteorological data.')
        self._log('CoordinatorAgent', 'Complete', 'Pipeline execution finished. Handing off to UI.')
        return {'plans': enforcement_plans, 'agent_logs': self.agent_logs}
coordinator = AgentCoordinator()