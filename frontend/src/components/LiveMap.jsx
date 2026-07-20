import { useEffect, useRef, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, useMap, LayersControl, GeoJSON } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import './LiveMap.css';

function aqiColor(aqi) {
  if (aqi <= 50)  return '#00C896';
  if (aqi <= 100) return '#8BC34A';
  if (aqi <= 200) return '#F5C518';
  if (aqi <= 300) return '#FF7043';
  if (aqi <= 400) return '#E53935';
  return '#880E4F';
}

function aqiLabel(aqi) {
  if (aqi <= 50)  return 'Good';
  if (aqi <= 100) return 'Satisfactory';
  if (aqi <= 200) return 'Moderate';
  if (aqi <= 300) return 'Poor';
  if (aqi <= 400) return 'Very Poor';
  return 'Severe';
}

function aqiRadius(aqi) {
  if (aqi <= 50)  return 12;
  if (aqi <= 100) return 14;
  if (aqi <= 200) return 16;
  if (aqi <= 300) return 19;
  if (aqi <= 400) return 22;
  return 26;
}

const CITY_CENTERS = {
  Delhi:     [28.6139, 77.2090],
  Mumbai:    [19.0760, 72.8777],
  Kolkata:   [22.5726, 88.3639],
  Chennai:   [13.0827, 80.2707],
  Bengaluru: [12.9716, 77.5946],
  Hyderabad: [17.3850, 78.4867],
  Ahmedabad: [23.0225, 72.5714],
  Pune:      [18.5204, 73.8567],
  All:       [20.5937, 78.9629],
};

const CITY_ZOOM = {
  Delhi:10, Mumbai:10, Kolkata:11, Chennai:10,
  Bengaluru:11, Hyderabad:11, Ahmedabad:11, Pune:11,
  All:5,
};

function FlyToCity({ city }) {
  const map = useMap();
  useEffect(() => {
    const key = city || 'All';
    const center = CITY_CENTERS[key] || CITY_CENTERS.All;
    const zoom   = CITY_ZOOM[key]   || 5;
    map.flyTo(center, zoom, { duration: 1.2 });
  }, [city, map]);
  return null;
}

function StationPopup({ station, onSelect, onRunDispersion, dispersionLoading }) {
  const color = aqiColor(station.aqi);
  return (
    <Popup className="vn-popup">
      <div className="vn-popup-inner">
        <div className="vn-popup-header">
          <div>
            <div className="vn-popup-name">{station.station_name}</div>
            <div className="vn-popup-city">{station.city} · {station.ward || 'N/A'}</div>
          </div>
          <div className="vn-popup-aqi" style={{ color }}>
            <span className="vn-popup-aqi-val">{Math.round(station.aqi)}</span>
            <span className="vn-popup-aqi-unit">AQI</span>
          </div>
        </div>
        <div className="vn-popup-category" style={{ color, background: `${color}18`, borderColor: `${color}30` }}>
          {aqiLabel(station.aqi)}
        </div>
        <div className="vn-popup-pollutants">
          {station.pollutants?.pm25 != null && <div className="vn-pollutant"><span>PM2.5</span><span>{station.pollutants.pm25}</span></div>}
          {station.pollutants?.pm10 != null && <div className="vn-pollutant"><span>PM10</span><span>{station.pollutants.pm10}</span></div>}
          {station.pollutants?.no2  != null && <div className="vn-pollutant"><span>NO₂</span><span>{station.pollutants.no2}</span></div>}
          {station.pollutants?.o3   != null && <div className="vn-pollutant"><span>O₃</span><span>{station.pollutants.o3}</span></div>}
        </div>
        <div className="vn-popup-dominant">
          Dominant: <strong>{station.dominant_pollutant}</strong>
        </div>
        <div style={{ display: 'flex', gap: '8px', marginTop: '4px' }}>
          <button className="vn-popup-forecast-btn" onClick={() => onSelect(station)} style={{ flex: 1 }}>
            📈 View Forecast
          </button>
          <button className="vn-popup-forecast-btn" onClick={() => onRunDispersion(station)} disabled={dispersionLoading} style={{ flex: 1, background: '#10B9811A', color: '#10B981', borderColor: '#10B98133', opacity: dispersionLoading ? 0.5 : 1 }}>
            {dispersionLoading ? '⏳ Simulating...' : '🌪 Simulate Plume'}
          </button>
        </div>
        <div className="vn-popup-source" style={{ color: '#EAB308', fontWeight: 600 }}>
          {station.source === 'waqi' ? '📡 LIVE IoT CAAQMS NODE' : '🔵 Cached Data'} ·{' '}
          {station.last_updated ? new Date(station.last_updated).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }) : ''}
        </div>
      </div>
    </Popup>
  );
}

function AQILegend() {
  const bands = [
    { label: 'Good',        range: '0–50',   color: '#00C896' },
    { label: 'Satisfactory',range: '51–100', color: '#8BC34A' },
    { label: 'Moderate',    range: '101–200',color: '#F5C518' },
    { label: 'Poor',        range: '201–300',color: '#FF7043' },
    { label: 'Very Poor',   range: '301–400',color: '#E53935' },
    { label: 'Severe',      range: '400+',   color: '#880E4F' },
  ];
  return (
    <div className="vn-legend">
      <div className="vn-legend-title">AQI Index</div>
      {bands.map(b => (
        <div key={b.label} className="vn-legend-row">
          <span className="vn-legend-dot" style={{ background: b.color, boxShadow: `0 0 6px ${b.color}` }} />
          <span className="vn-legend-label">{b.label}</span>
          <span className="vn-legend-range">{b.range}</span>
        </div>
      ))}
    </div>
  );
}

function LoadingOverlay() {
  return (
    <div className="vn-map-overlay">
      <div className="vn-map-loading">
        <div className="vn-map-spinner" />
        <span>Loading station data…</span>
      </div>
    </div>
  );
}

function StationCount({ count }) {
  return (
    <div className="vn-map-station-count">
      📍 {count} station{count !== 1 ? 's' : ''}
    </div>
  );
}

export default function LiveMap({ city, stations = [], wards = [], loading, onStationSelect }) {
  const centerKey = city || 'All';
  const center = CITY_CENTERS[centerKey] || CITY_CENTERS.All;
  const zoom   = CITY_ZOOM[centerKey]   || 5;

  const [dispersionData, setDispersionData] = useState(null);
  const [dispersionLoading, setDispersionLoading] = useState(false);
  const [playbackTime, setPlaybackTime] = useState(24);
  const [isPlaying, setIsPlaying] = useState(false);

  useEffect(() => {
    let interval;
    if (isPlaying) {
      interval = setInterval(() => {
        setPlaybackTime(t => (t >= 24 ? 0 : t + 1));
      }, 800);
    }
    return () => clearInterval(interval);
  }, [isPlaying]);

  const displayTime = new Date(Date.now() - (24 - playbackTime) * 3600000).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

  const handleRunDispersion = async (station) => {
    setDispersionLoading(true);
    setDispersionData(null);
    try {
      const res = await fetch(`/api/dispersion?lat=${station.lat}&lon=${station.lon}&aqi=${station.aqi}`);
      const data = await res.json();
      setDispersionData(data);
      
      const closeBtn = document.querySelector('.leaflet-popup-close-button');
      if (closeBtn) closeBtn.click();
    } catch (err) {
      console.error("Dispersion fetch failed", err);
    } finally {
      setDispersionLoading(false);
    }
  };

  return (
    <div className="vn-livemap">
      <MapContainer
        center={center}
        zoom={zoom}
        className="vn-leaflet-map"
        zoomControl={true}
      >
        <LayersControl position="topright">
          <LayersControl.BaseLayer checked name="Carto Dark (Default)">
            <TileLayer
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
              attribution='© CARTO'
              maxZoom={18}
            />
          </LayersControl.BaseLayer>
          <LayersControl.BaseLayer name="NASA MODIS AOD (Aerosols)">
            <TileLayer
              url="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_Aerosol/default/2023-10-01/GoogleMapsCompatible_Level6/{z}/{y}/{x}.png"
              attribution='NASA GIBS'
              opacity={0.7}
              maxZoom={18}
            />
          </LayersControl.BaseLayer>
        </LayersControl>

        <FlyToCity city={city} />

        {}
        {dispersionData && (
          <GeoJSON 
            data={dispersionData} 
            key={JSON.stringify(dispersionData)}
            style={{ color: '#10B981', weight: 2, fillColor: '#10B981', fillOpacity: 0.3 }}
          />
        )}

        {}
        {wards.map(ward => {
          const color = aqiColor(ward.avg_aqi);
          return (
            <CircleMarker
              key={`ward-${ward.ward_id}`}
              center={[ward.lat, ward.lon]}
              radius={28}
              pathOptions={{
                color: color,
                fillColor: color,
                fillOpacity: 0.08,
                weight: 1,
                opacity: 0.3,
              }}
            />
          );
        })}

        {}
        {stations.map(station => {
          const color  = aqiColor(station.aqi);
          const radius = aqiRadius(station.aqi);
          return (
            <CircleMarker
              key={station.station_id}
              center={[station.lat, station.lon]}
              radius={radius}
              pathOptions={{
                color: color,
                fillColor: color,
                fillOpacity: 0.85,
                weight: 2,
              }}
            >
              <StationPopup station={station} onSelect={onStationSelect} onRunDispersion={handleRunDispersion} dispersionLoading={dispersionLoading} />
            </CircleMarker>
          );
        })}
      </MapContainer>

      <AQILegend />
      <StationCount count={stations.length} />
      
      {}
      <div className="vn-time-scrubber glass-card">
        <button className="vn-play-btn" onClick={() => setIsPlaying(!isPlaying)}>
          {isPlaying ? '⏸' : '▶️'}
        </button>
        <div className="vn-scrubber-track">
          <div className="vn-scrubber-labels">
            <span>-24h</span>
            <span>{displayTime}</span>
            <span>Live</span>
          </div>
          <input 
            type="range" 
            min="0" 
            max="24" 
            value={playbackTime}
            onChange={e => { setIsPlaying(false); setPlaybackTime(parseInt(e.target.value)); }}
          />
        </div>
      </div>

      {loading && <LoadingOverlay />}
    </div>
  );
}
