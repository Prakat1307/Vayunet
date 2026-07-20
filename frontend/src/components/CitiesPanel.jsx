import { useState, useEffect } from 'react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Cell, RadarChart, Radar,
  PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts';
import './CitiesPanel.css';

const CITIES = ['Delhi','Mumbai','Kolkata','Chennai','Bengaluru','Hyderabad','Ahmedabad','Pune'];

function aqiColor(aqi) {
  if (aqi <= 50)  return '#00C896';
  if (aqi <= 100) return '#8BC34A';
  if (aqi <= 200) return '#F5C518';
  if (aqi <= 300) return '#FF7043';
  if (aqi <= 400) return '#E53935';
  return '#880E4F';
}

function aqiCategory(aqi) {
  if (aqi <= 50)  return 'Good';
  if (aqi <= 100) return 'Satisfactory';
  if (aqi <= 200) return 'Moderate';
  if (aqi <= 300) return 'Poor';
  if (aqi <= 400) return 'Very Poor';
  return 'Severe';
}

function CityAQICard({ city, data, loading }) {
  if (loading) return <div className="city-card skeleton" style={{ height: 160 }} />;

  if (!data || data.length === 0) {
    return (
      <div className="city-card city-card-empty">
        <div className="city-card-name">{city}</div>
        <div style={{ color: 'var(--text-muted)', fontSize: 12 }}>No data available</div>
      </div>
    );
  }

  const avgAQI = Math.round(data.reduce((sum, s) => sum + s.aqi, 0) / data.length);
  const maxAQI = Math.round(Math.max(...data.map(s => s.aqi)));
  const minAQI = Math.round(Math.min(...data.map(s => s.aqi)));
  const color   = aqiColor(avgAQI);
  const cat     = aqiCategory(avgAQI);
  const worstStation = data.find(s => s.aqi === Math.max(...data.map(s => s.aqi)));

  return (
    <div className="city-card" style={{ borderTopColor: color }}>
      <div className="city-card-header">
        <div className="city-card-name">{city}</div>
        <div className="city-card-avg" style={{ color }}>
          {avgAQI}
          <span className="city-card-avg-unit">AQI</span>
        </div>
      </div>
      <div className="city-card-category" style={{ color, background: `${color}15` }}>
        {cat}
      </div>
      <div className="city-card-stats">
        <div className="city-stat">
          <span className="city-stat-label">Stations</span>
          <span className="city-stat-val">{data.length}</span>
        </div>
        <div className="city-stat">
          <span className="city-stat-label">Max AQI</span>
          <span className="city-stat-val" style={{ color: aqiColor(maxAQI) }}>{maxAQI}</span>
        </div>
        <div className="city-stat">
          <span className="city-stat-label">Min AQI</span>
          <span className="city-stat-val" style={{ color: aqiColor(minAQI) }}>{minAQI}</span>
        </div>
      </div>
      {worstStation && (
        <div className="city-worst">
          🔴 Worst: <strong>{worstStation.station_name}</strong>
          <span style={{ color: aqiColor(worstStation.aqi), marginLeft: 4 }}>({Math.round(worstStation.aqi)})</span>
        </div>
      )}
    </div>
  );
}

function CustomBarTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const aqi = payload[0]?.value;
  return (
    <div className="cities-tooltip">
      <div className="ct-station">{label}</div>
      <div className="ct-aqi" style={{ color: aqiColor(aqi) }}>
        {Math.round(aqi)} AQI — {aqiCategory(aqi)}
      </div>
    </div>
  );
}

function StationsBarChart({ cityData }) {
  const all = Object.entries(cityData).flatMap(([city, stations]) =>
    stations.map(s => ({
      name: s.station_name,
      aqi:  s.aqi,
      city,
    }))
  ).sort((a, b) => b.aqi - a.aqi);

  if (all.length === 0) return null;

  return (
    <div className="cities-chart-wrap">
      <div className="cities-chart-title">All Stations — AQI Comparison</div>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={all} margin={{ top: 4, right: 16, left: -16, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            angle={-35}
            textAnchor="end"
            interval={0}
          />
          <YAxis
            tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            domain={[0, 'auto']}
          />
          <Tooltip content={<CustomBarTooltip />} cursor={{ fill: 'rgba(255,255,255,0.04)' }} />
          <Bar dataKey="aqi" radius={[4, 4, 0, 0]} maxBarSize={40}>
            {all.map((entry, i) => (
              <Cell key={i} fill={aqiColor(entry.aqi)} fillOpacity={0.85} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function CityRadarChart({ cityData }) {
  const pollutants = ['pm25', 'pm10', 'no2', 'o3'];
  const labels     = { pm25: 'PM2.5', pm10: 'PM10', no2: 'NO₂', o3: 'O₃' };
  const colors     = { Delhi: '#63B3ED', Mumbai: '#00C896', Chennai: '#F5C518' };

  const radarData = pollutants.map(p => {
    const row = { pollutant: labels[p] };
    Object.entries(cityData).forEach(([city, stations]) => {
      const vals = stations.map(s => s.pollutants?.[p]).filter(v => v != null);
      row[city] = vals.length ? Math.round(vals.reduce((a, b) => a + b, 0) / vals.length) : 0;
    });
    return row;
  });

  const hasSomeData = radarData.some(r => Object.values(r).some(v => typeof v === 'number' && v > 0));
  if (!hasSomeData) return null;

  return (
    <div className="cities-chart-wrap">
      <div className="cities-chart-title">Pollutant Radar — City Averages (μg/m³)</div>
      <div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginBottom: 8 }}>
        {Object.entries(colors).map(([c, col]) => (
          <div key={c} style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 11 }}>
            <span style={{ width: 10, height: 10, borderRadius: '50%', background: col, display: 'inline-block' }} />
            <span style={{ color: 'var(--text-secondary)' }}>{c}</span>
          </div>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <RadarChart data={radarData}>
          <PolarGrid stroke="rgba(255,255,255,0.08)" />
          <PolarAngleAxis dataKey="pollutant" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
          <PolarRadiusAxis tick={{ fill: 'var(--text-muted)', fontSize: 9 }} />
          {Object.entries(colors).map(([city, color]) => (
            <Radar
              key={city}
              name={city}
              dataKey={city}
              stroke={color}
              fill={color}
              fillOpacity={0.12}
              strokeWidth={2}
            />
          ))}
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function CitiesPanel() {
  const [cityData, setCityData]   = useState({ Delhi: [], Mumbai: [], Chennai: [] });
  const [loading, setLoading]     = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    Promise.all(
      CITIES.map(city =>
        fetch(`/api/stations?city=${city}`)
          .then(r => r.ok ? r.json() : [])
          .catch(() => [])
      )
    ).then(results => {
      if (!alive) return;
      const data = {};
      CITIES.forEach((city, i) => { data[city] = Array.isArray(results[i]) ? results[i] : []; });
      setCityData(data);
      setLoading(false);
    });
    return () => { alive = false; };
  }, []);

  return (
    <div className="cities-panel">
      <div className="vn-view-header">
        <h1 className="vn-view-title">🏙️ Multi-City Comparison Dashboard</h1>
        <p className="vn-view-subtitle">
          Real-time AQI comparison across Delhi, Mumbai &amp; Chennai
        </p>
      </div>

      {}
      <div className="cities-grid">
        {CITIES.map(city => (
          <CityAQICard
            key={city}
            city={city}
            data={cityData[city]}
            loading={loading}
          />
        ))}
      </div>

      {}
      {!loading && (
        <div className="cities-charts">
          <StationsBarChart cityData={cityData} />
          <CityRadarChart   cityData={cityData} />
        </div>
      )}

      {}
      {!loading && (
        <div className="cities-table-wrap">
          <div className="cities-chart-title">All Stations — Detailed View</div>
          <table className="cities-table">
            <thead>
              <tr>
                <th>Station</th>
                <th>City</th>
                <th>Ward</th>
                <th>AQI</th>
                <th>Category</th>
                <th>PM2.5</th>
                <th>PM10</th>
                <th>NO₂</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {Object.values(cityData).flat()
                .sort((a, b) => b.aqi - a.aqi)
                .map(s => (
                  <tr key={s.station_id}>
                    <td className="cities-td-name">{s.station_name}</td>
                    <td>{s.city}</td>
                    <td style={{ color: 'var(--text-muted)' }}>{s.ward || '—'}</td>
                    <td>
                      <span className="cities-aqi-badge" style={{ color: aqiColor(s.aqi), background: `${aqiColor(s.aqi)}15` }}>
                        {Math.round(s.aqi)}
                      </span>
                    </td>
                    <td style={{ color: aqiColor(s.aqi), fontSize: 11 }}>{aqiCategory(s.aqi)}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{s.pollutants?.pm25?.toFixed(0) ?? '—'}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{s.pollutants?.pm10?.toFixed(0) ?? '—'}</td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{s.pollutants?.no2?.toFixed(0)  ?? '—'}</td>
                    <td>
                      <span className={`cities-source-badge ${s.source === 'waqi' ? 'live' : 'cached'}`}>
                        {s.source === 'waqi' ? 'Live' : 'Cached'}
                      </span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
