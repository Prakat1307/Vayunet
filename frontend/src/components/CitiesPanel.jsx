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
  const [intelData, setIntelData] = useState(null);
  const [loading, setLoading]     = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    
    Promise.all([
      Promise.all(CITIES.map(city => fetch(`/api/stations?city=${city}`).then(r => r.ok ? r.json() : []).catch(() => []))),
      fetch('/api/cities/intelligence').then(r => r.ok ? r.json() : null).catch(() => null)
    ]).then(([stationResults, intelligence]) => {
      if (!alive) return;
      const data = {};
      CITIES.forEach((city, i) => { data[city] = Array.isArray(stationResults[i]) ? stationResults[i] : []; });
      setCityData(data);
      setIntelData(intelligence);
      setLoading(false);
    });

    return () => { alive = false; };
  }, []);

  return (
    <div className="cities-panel">
      <div className="vn-view-header">
        <h1 className="vn-view-title">🏙️ Multi-City Comparative Intelligence Dashboard</h1>
        <p className="vn-view-subtitle">
          Real-time comparative trends, policy recommendations, intervention effectiveness &amp; compliance leaderboards across 8 urban centers
        </p>
      </div>

      {/* City Cards Grid */}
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

      {/* Cross-City Policy Recommendation Section */}
      {intelData?.policy_recommendations && (
        <div style={{ marginBottom: '28px' }}>
          <div className="cities-chart-title" style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>🤝 Cross-City Policy Transfer Recommender</span>
            <span style={{ fontSize: '11px', color: '#10B981', fontWeight: 500 }}>(Proven Interventions from Peer Metros)</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            {intelData.policy_recommendations.map(rec => (
              <div key={rec.recommendation_id} className="glass-card" style={{ padding: '14px', borderRadius: '10px', borderLeft: '3px solid #10B981' }}>
                <div style={{ fontSize: '11px', color: '#10B981', fontWeight: 700, textTransform: 'uppercase', marginBottom: '4px' }}>
                  {rec.source_city} ➔ {rec.target_city} ({rec.target_ward})
                </div>
                <div style={{ fontSize: '13px', fontWeight: 700, color: '#F3F4F6', marginBottom: '6px' }}>
                  {rec.recommended_policy}
                </div>
                <div style={{ fontSize: '11px', color: '#9CA3AF', marginBottom: '8px' }}>
                  <strong>Target Problem:</strong> {rec.problem_area}
                </div>
                <div style={{ fontSize: '11px', background: 'rgba(16,185,129,0.1)', color: '#6EE7B7', padding: '6px 8px', borderRadius: '6px' }}>
                  💡 Expected AQI Drop: <strong>-{rec.expected_aqi_drop_pct}%</strong> ({rec.evidence_base})
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Intervention Effectiveness Ledger & Municipal Compliance Leaderboard */}
      {!loading && intelData && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '16px', marginBottom: '28px' }}>
          {/* Intervention Effectiveness Ledger */}
          <div className="cities-chart-wrap">
            <div className="cities-chart-title">📊 Pre vs Post Intervention Effectiveness Ledger</div>
            <table className="cities-table" style={{ fontSize: '12px' }}>
              <thead>
                <tr>
                  <th>City / Ward</th>
                  <th>Intervention Strategy</th>
                  <th>Pre / Post AQI</th>
                  <th>AQI Delta</th>
                  <th>Pollutant Impact</th>
                </tr>
              </thead>
              <tbody>
                {intelData.intervention_history.map(item => (
                  <tr key={item.id}>
                    <td>
                      <strong style={{ color: '#E5E7EB' }}>{item.city}</strong><br/>
                      <span style={{ fontSize: '10px', color: '#9CA3AF' }}>{item.ward}</span>
                    </td>
                    <td style={{ maxWidth: '180px' }}>{item.intervention_name}</td>
                    <td style={{ fontFamily: 'var(--font-mono)' }}>
                      <span style={{ color: '#EF4444' }}>{Math.round(item.pre_aqi)}</span> ➔ <span style={{ color: '#10B981' }}>{Math.round(item.post_aqi)}</span>
                    </td>
                    <td>
                      <span style={{ color: '#10B981', fontWeight: 700, background: 'rgba(16,185,129,0.1)', padding: '2px 6px', borderRadius: '4px' }}>
                        -{item.reduction_pct}%
                      </span>
                    </td>
                    <td style={{ color: '#6EE7B7', fontSize: '11px' }}>{item.pollutant_reduced}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Municipal Compliance Leaderboard */}
          <div className="cities-chart-wrap">
            <div className="cities-chart-title">🏆 Municipal Compliance Leaderboard</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {intelData.compliance_leaderboard.map(c => (
                <div key={c.city} style={{ background: 'rgba(255,255,255,0.02)', padding: '8px 10px', borderRadius: '6px', borderLeft: `3px solid ${c.rank <= 2 ? '#10B981' : (c.rank <= 6 ? '#F5C518' : '#EF4444')}` }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', fontWeight: 600, color: '#E5E7EB', marginBottom: '4px' }}>
                    <span>#{c.rank} {c.city}</span>
                    <span style={{ fontFamily: 'var(--font-mono)', color: c.rank <= 2 ? '#10B981' : '#F5C518' }}>{c.overall_compliance_score} / 100</span>
                  </div>
                  <div style={{ width: '100%', height: '5px', background: '#374151', borderRadius: '3px', overflow: 'hidden' }}>
                    <div style={{ width: `${c.overall_compliance_score}%`, height: '100%', background: c.rank <= 2 ? '#10B981' : (c.rank <= 6 ? '#F5C518' : '#EF4444') }} />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: '#9CA3AF', marginTop: '4px' }}>
                    <span>Const: {c.construction_dust_compliance_pct}%</span>
                    <span>CEMS: {c.industrial_cems_compliance_pct}%</span>
                    <span>PUC: {c.traffic_puc_check_compliance_pct}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Comparative Charts */}
      {!loading && (
        <div className="cities-charts">
          <StationsBarChart cityData={cityData} />
          <CityRadarChart   cityData={cityData} />
        </div>
      )}

      {/* Detailed Stations Table */}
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
