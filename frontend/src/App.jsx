import { useState, useEffect, useCallback } from 'react';
import LiveMap from './components/LiveMap';
import ForecastPanel from './components/ForecastPanel';
import AdvisoryPanel from './components/AdvisoryPanel';
import EnforcementPanel from './components/EnforcementPanel';
import CitiesPanel from './components/CitiesPanel';
import SettingsModal from './components/SettingsModal';
import ExecutiveDashboard from './components/ExecutiveDashboard';
import { playClickSound, playAlertSound } from './utils/sounds';
import './index.css';
import './App.css';

const ALL_CITIES = ['Delhi','Mumbai','Kolkata','Chennai','Bengaluru','Hyderabad','Ahmedabad','Pune'];

const ICONS = {
  map: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/>
      <line x1="9" y1="3" x2="9" y2="18"/>
      <line x1="15" y1="6" x2="15" y2="21"/>
    </svg>
  ),
  advisory: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78z"/>
    </svg>
  ),
  enforcement: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
    </svg>
  ),
  cities: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2"/>
      <path d="M3 9h18M9 21V9"/>
    </svg>
  ),
  settings: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="3"/>
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
    </svg>
  ),
  dashboard: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="7" height="7"></rect>
      <rect x="14" y="3" width="7" height="7"></rect>
      <rect x="14" y="14" width="7" height="7"></rect>
      <rect x="3" y="14" width="7" height="7"></rect>
    </svg>
  ),
};

const NAV_ITEMS = [
  { id:'dashboard',   label:'Dashboard', icon: ICONS.dashboard },
  { id:'map',         label:'Map',     icon: ICONS.map },
  { id:'advisory',   label:'Health',  icon: ICONS.advisory },
  { id:'enforcement',label:'Enforce', icon: ICONS.enforcement },
  { id:'cities',     label:'Cities',  icon: ICONS.cities },
];

function Sidebar({ activeView, onViewChange, onOpenSettings }) {
  return (
    <aside className="vn-sidebar">
      <div className="vn-logo">
        <div className="vn-logo-mark">VN</div>
      </div>
      <nav className="vn-nav">
        {NAV_ITEMS.map(item => (
          <button
            key={item.id}
            id={`nav-${item.id}`}
            className={`vn-nav-btn ${activeView === item.id ? 'active' : ''}`}
            onClick={() => { playClickSound(); onViewChange(item.id); }}
            title={item.label}
          >
            {item.icon}
          </button>
        ))}
      </nav>
      <div className="vn-sidebar-bottom">
        <button className="vn-nav-btn" title="Settings" onClick={onOpenSettings}>
          {ICONS.settings}
        </button>
      </div>
    </aside>
  );
}

function Header({ city, onCityChange, lastFetch, stationCount }) {
  const isLive = !!lastFetch;
  const [showNotifications, setShowNotifications] = useState(false);

  return (
    <header className="vn-header">
      <div className="vn-header-left">
        <div className="vn-wordmark">
          VayuNet
          <span className="vn-wordmark-divider" />
          <span className="vn-wordmark-sub">Urban Air Quality Intelligence · ET Hackathon 2.0</span>
        </div>
        <div className="vn-live-chip">
          <span className="vn-live-dot" />
          {isLive ? 'LIVE' : 'CACHED'} · {stationCount} stations
        </div>
      </div>
      <div className="vn-header-right">
        <div className="vn-city-selector">
          <button
            className={`vn-city-btn ${city === null ? 'active' : ''}`}
            onClick={() => onCityChange(null)}
          >All</button>
          {ALL_CITIES.map(c => (
            <button
              key={c}
              className={`vn-city-btn ${city === c ? 'active' : ''}`}
              onClick={() => onCityChange(c)}
            >{c}</button>
          ))}
        </div>
        
        <div style={{ position: 'relative' }}>
          <button 
            className="vn-nav-btn" 
            style={{ width: '40px', height: '40px', background: 'transparent' }}
            onClick={() => { playClickSound(); setShowNotifications(!showNotifications); }}
          >
            <span style={{ position: 'absolute', top: 8, right: 8, width: 8, height: 8, background: '#EF4444', borderRadius: '50%', boxShadow: '0 0 8px #EF4444' }}></span>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
              <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
            </svg>
          </button>
          
          {showNotifications && (
            <div className="vn-notifications-dropdown" style={{
              position: 'absolute', top: '50px', right: 0, width: '320px', background: '#0F172A',
              border: '1px solid #334155', borderRadius: '8px', zIndex: 1000,
              boxShadow: '0 10px 40px rgba(0,0,0,0.8)', padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px'
            }}>
              <h3 style={{ margin: 0, fontSize: '1rem', borderBottom: '1px solid #334155', paddingBottom: '8px', color: '#F8FAFC' }}>Alert Center</h3>
              <div style={{ fontSize: '0.85rem', color: '#FCA5A5', display: 'flex', gap: '8px', lineHeight: '1.4' }}>
                <span>🚨</span> <div><b>CRITICAL:</b> PM2.5 spike detected in Anand Vihar. Auto-generating enforcement...</div>
              </div>
              <div style={{ fontSize: '0.85rem', color: '#FDE047', display: 'flex', gap: '8px', lineHeight: '1.4' }}>
                <span>🛰️</span> <div><b>SATELLITE:</b> MODIS VIIRS thermal anomaly detected near Punjab.</div>
              </div>
              <div style={{ fontSize: '0.85rem', color: '#86EFAC', display: 'flex', gap: '8px', lineHeight: '1.4' }}>
                <span>✅</span> <div><b>SYSTEM:</b> Forecast engine regenerated predictions successfully.</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

function MapView({ city, stations, wards, loadingStations }) {
  const [sidePanelTab, setSidePanelTab] = useState('forecast');
  const [selectedStation, setSelectedStation] = useState(null);

  return (
    <div className="vn-map-view">
      <div className="vn-map-wrap">
        <LiveMap
          city={city}
          stations={stations}
          wards={wards}
          loading={loadingStations}
          onStationSelect={(s) => { setSelectedStation(s); setSidePanelTab('forecast'); }}
        />
      </div>
      <div className="vn-side-panel">
        <div className="vn-panel-tabs">
          <button
            className={`vn-panel-tab ${sidePanelTab === 'forecast' ? 'active' : ''}`}
            onClick={() => setSidePanelTab('forecast')}
          >Forecast</button>
          <button
            className={`vn-panel-tab ${sidePanelTab === 'advisory' ? 'active' : ''}`}
            onClick={() => setSidePanelTab('advisory')}
          >Advisory</button>
        </div>
        <div className="vn-panel-content">
          {sidePanelTab === 'forecast' && (
            <ForecastPanel
              stationId={selectedStation?.station_id}
              stationName={selectedStation?.station_name}
              city={city}
            />
          )}
          {sidePanelTab === 'advisory' && (
            <AdvisoryPanel city={city} />
          )}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [activeView, setActiveView] = useState('dashboard');
  const [city, setCity]             = useState(null);
  const [stations, setStations]     = useState([]);
  const [wards, setWards]           = useState([]);
  const [loadingStations, setLoading] = useState(true);
  const [lastFetch, setLastFetch]   = useState(null);
  const [showSettings, setShowSettings] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [healthRes, stationsRes, wardsRes] = await Promise.all([
        fetch('/api/health'),
        fetch(city ? `/api/stations?city=${city}` : '/api/stations'),
        fetch(city ? `/api/wards?city=${city}`    : '/api/wards'),
      ]);
      const [health, stationsData, wardsData] = await Promise.all([
        healthRes.json(), stationsRes.json(), wardsRes.json(),
      ]);
      setStations(Array.isArray(stationsData) ? stationsData : []);
      setWards(Array.isArray(wardsData) ? wardsData : []);
      setLastFetch(health.last_live_fetch || null);
    } catch (err) {
      console.error('Data fetch failed:', err);
    } finally {
      setLoading(false);
    }
  }, [city]);

  useEffect(() => { fetchData(); }, [fetchData]);
  useEffect(() => {
    const id = setInterval(fetchData, 5 * 60 * 1000);
    return () => clearInterval(id);
  }, [fetchData]);

  useEffect(() => {
    setTimeout(playAlertSound, 2000);
  }, []);

  return (
    <div className="vn-layout">
      {showSettings && <SettingsModal onClose={() => { playClickSound(); setShowSettings(false); }} />}
      <Sidebar activeView={activeView} onViewChange={setActiveView} onOpenSettings={() => { playClickSound(); setShowSettings(true); }} />
      <div className="vn-main">
        <Header city={city} onCityChange={setCity} lastFetch={lastFetch} stationCount={stations.length} />
        <div className="vn-content">
          {activeView === 'dashboard' && (
            <ExecutiveDashboard stationCount={stations.length} city={city} />
          )}
          {activeView === 'map' && (
            <MapView city={city} stations={stations} wards={wards} loadingStations={loadingStations} />
          )}
          {activeView === 'advisory' && (
            <div className="vn-full-view">
              <AdvisoryPanel city={city} />
            </div>
          )}
          {activeView === 'enforcement' && (
            <div className="vn-full-view">
              <EnforcementPanel stations={stations} wards={wards} city={city} />
            </div>
          )}
          {activeView === 'cities' && (
            <div className="vn-full-view">
              <CitiesPanel />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
