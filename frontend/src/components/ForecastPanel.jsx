import { useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts';
import './ForecastPanel.css';

function getAQIColor(aqi) {
  if (aqi <= 50)  return '#009865';
  if (aqi <= 100) return '#93C572';
  if (aqi <= 200) return '#E6C200';
  if (aqi <= 300) return '#FF7E00';
  if (aqi <= 400) return '#FF0000';
  return '#7E0023';
}

function getCategory(aqi) {
  if (aqi <= 50)  return 'Good';
  if (aqi <= 100) return 'Satisfactory';
  if (aqi <= 200) return 'Moderate';
  if (aqi <= 300) return 'Poor';
  if (aqi <= 400) return 'Very Poor';
  return 'Severe';
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const pred = payload.find(p => p.dataKey === 'predicted_aqi')?.value;
  const lo = payload.find(p => p.dataKey === 'lower_bound')?.value;
  const hi = payload.find(p => p.dataKey === 'upper_bound')?.value;
  if (pred == null) return null;
  const color = getAQIColor(pred);
  return (
    <div className="forecast-tooltip glass-card">
      <div className="ft-time">{label}</div>
      <div className="ft-aqi" style={{ color }}>
        {Math.round(pred)} <span className="ft-cat">({getCategory(pred)})</span>
      </div>
      {lo != null && hi != null && (
        <div className="ft-range">Range: {Math.round(lo)}–{Math.round(hi)}</div>
      )}
    </div>
  );
}

function RMSEBadge({ evaluation }) {
  if (!evaluation) return null;
  const { rmse, baseline_rmse, improvement_pct } = evaluation;
  const isImproved = improvement_pct > 0;
  return (
    <div className={`rmse-badge ${isImproved ? 'improved' : 'baseline'}`}>
      <div className="rmse-model">
        <span className="rmse-label">Model RMSE</span>
        <span className="rmse-val">{rmse.toFixed(1)}</span>
      </div>
      <div className="rmse-vs">vs</div>
      <div className="rmse-baseline">
        <span className="rmse-label">Baseline</span>
        <span className="rmse-val">{baseline_rmse.toFixed(1)}</span>
      </div>
      <div className={`rmse-improvement ${isImproved ? 'positive' : 'negative'}`}>
        {isImproved ? '▼' : '▲'} {Math.abs(improvement_pct).toFixed(1)}% {isImproved ? 'better' : 'worse'}
      </div>
    </div>
  );
}

const AQI_THRESHOLDS = [
  { value: 50,  label: 'Good',        color: '#009865' },
  { value: 100, label: 'Satisfactory', color: '#93C572' },
  { value: 200, label: 'Moderate',    color: '#E6C200' },
  { value: 300, label: 'Poor',        color: '#FF7E00' },
  { value: 400, label: 'Very Poor',   color: '#FF0000' },
];

export default function ForecastPanel({ stationId, stationName, city = 'Delhi' }) {
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [horizon, setHorizon] = useState(72);
  const [error, setError] = useState(null);
  const [seasonalData, setSeasonalData] = useState(null);
  const [trafficData, setTrafficData] = useState(null);

  useEffect(() => {
    if (!stationId) return;
    setLoading(true);
    setError(null);
    fetch(`/api/forecast/${stationId}?hours=${horizon}`)
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(d => { setForecast(d); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, [stationId, horizon]);

  useEffect(() => {
    const targetCity = city || 'Delhi';
    fetch(`/api/calendar/emissions?city=${targetCity}`)
      .then(r => r.json())
      .then(d => setSeasonalData(d))
      .catch(e => console.error("Seasonal calendar fetch error", e));

    fetch(`/api/traffic/forecast?city=${targetCity}&hours=${horizon}`)
      .then(r => r.json())
      .then(d => setTrafficData(d))
      .catch(e => console.error("Traffic forecast fetch error", e));
  }, [city, horizon]);

  if (!stationId) {
    return (
      <div className="forecast-panel forecast-empty">
        <div className="fp-empty-icon">📈</div>
        <div className="fp-empty-text">Select a station on the map to view its 72-hour AQI forecast</div>
      </div>
    );
  }

  const chartData = forecast?.points?.map(pt => ({
    time: new Date(pt.timestamp).toLocaleString('en-IN', {
      month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false
    }),
    predicted_aqi: pt.predicted_aqi,
    lower_bound: pt.lower_bound,
    upper_bound: pt.upper_bound,
    fill: getAQIColor(pt.predicted_aqi),
  })) || [];

  const displayData = chartData.filter((_, i) => i % 4 === 0 || i === chartData.length - 1);

  const peakAQI = forecast?.points
    ? Math.max(...forecast.points.map(p => p.predicted_aqi))
    : null;
  const peakColor = peakAQI ? getAQIColor(peakAQI) : '#8b9cc7';

  return (
    <div className="forecast-panel">
      <div className="fp-header">
        <div>
          <div className="fp-title">📈 Predictive Analytics Engine (Prophet ML)</div>
          <div className="fp-subtitle">
            Forecast for {stationName || 'Unknown Station'}
          </div>
        </div>
        <div className="fp-horizon-selector">
          {[24, 48, 72].map(h => (
            <button
              key={h}
              className={`fp-horizon-btn ${horizon === h ? 'active' : ''}`}
              onClick={() => setHorizon(h)}
            >
              {h}h
            </button>
          ))}
        </div>
      </div>

      {loading && (
        <div className="fp-loading">
          <div className="fp-skeleton-chart skeleton" />
          <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: 13, marginTop: 12 }}>
            Running forecast model…
          </div>
        </div>
      )}

      {error && (
        <div className="fp-error">
          <span>⚠️</span> {error}
        </div>
      )}

      {!loading && !error && forecast && (
        <>
          {}
          <div className="fp-peak-row">
            <div className="fp-peak-card">
              <span className="fp-peak-label">Peak Forecast</span>
              <span className="fp-peak-val" style={{ color: peakColor }}>
                {peakAQI != null ? Math.round(peakAQI) : '—'}
              </span>
              <span className="fp-peak-cat">{peakAQI != null ? getCategory(peakAQI) : ''}</span>
            </div>
            <div className="fp-model-badge">
              <span className="fp-model-icon">🤖</span>
              <span>{forecast.model === 'prophet' ? 'Prophet' : 'Moving Avg'}</span>
            </div>
          </div>

          {}
          <RMSEBadge evaluation={forecast.evaluation} />

          {}
          <div className="fp-chart-area">
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={displayData} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
                <defs>
                  <linearGradient id="confGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor={peakColor} stopOpacity={0.2} />
                    <stop offset="95%" stopColor={peakColor} stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="lineGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor={peakColor} stopOpacity={0.9} />
                    <stop offset="95%" stopColor={peakColor} stopOpacity={0.6} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
                <XAxis
                  dataKey="time"
                  tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                  tickLine={false}
                  axisLine={false}
                  interval={Math.floor(displayData.length / 4)}
                />
                <YAxis
                  domain={[0, Math.min(500, (peakAQI || 300) + 80)]}
                  tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip content={<CustomTooltip />} />

                {}
                {AQI_THRESHOLDS.map(t => (
                  <ReferenceLine
                    key={t.value}
                    y={t.value}
                    stroke={t.color}
                    strokeDasharray="4 4"
                    strokeOpacity={0.3}
                    label={{ value: t.label, fill: t.color, fontSize: 9, opacity: 0.6 }}
                  />
                ))}

                {}
                <Area
                  type="monotone"
                  dataKey="upper_bound"
                  stroke="none"
                  fill="url(#confGrad)"
                  fillOpacity={1}
                />
                <Area
                  type="monotone"
                  dataKey="lower_bound"
                  stroke="none"
                  fill="var(--bg-secondary)"
                  fillOpacity={1}
                />

                {}
                <Area
                  type="monotone"
                  dataKey="predicted_aqi"
                  stroke={peakColor}
                  strokeWidth={2.5}
                  fill="url(#lineGrad)"
                  fillOpacity={0.15}
                  dot={false}
                  activeDot={{ r: 5, fill: peakColor, stroke: 'var(--bg-secondary)', strokeWidth: 2 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Seasonal Calendar & Traffic Regressor Widgets */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginTop: '12px' }}>
            {/* Seasonal Emission Calendar Card */}
            <div className="glass-card" style={{ padding: '10px 12px', borderRadius: '8px', fontSize: '12px' }}>
              <div style={{ fontWeight: 600, color: '#F3F4F6', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span>📅 Seasonal Emission Calendar</span>
              </div>
              {seasonalData?.active_events?.length > 0 ? (
                seasonalData.active_events.map(ev => (
                  <div key={ev.id} style={{ color: '#F87171', fontSize: '11px', marginTop: '2px' }}>
                    {ev.icon} <strong>{ev.name}</strong> ({ev.pm25_multiplier}x PM2.5)
                  </div>
                ))
              ) : (
                <div style={{ color: '#9CA3AF', fontSize: '11px' }}>No active seasonal emission alerts ({seasonalData?.combined_seasonal_multiplier || 1.0}x multiplier)</div>
              )}
            </div>

            {/* Traffic Congestion Predictor Card */}
            <div className="glass-card" style={{ padding: '10px 12px', borderRadius: '8px', fontSize: '12px' }}>
              <div style={{ fontWeight: 600, color: '#F3F4F6', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span>🚗 Traffic Congestion Predictor</span>
              </div>
              {trafficData?.traffic_series?.length > 0 ? (
                <div style={{ fontSize: '11px', color: '#6EE7B7' }}>
                  Peak Traffic Index: <strong>{Math.max(...trafficData.traffic_series.map(t => t.traffic_index))} / 100</strong><br/>
                  NO₂ Traffic Impact: <strong>+{Math.max(...trafficData.traffic_series.map(t => t.no2_emission_impact))} µg/m³</strong>
                </div>
              ) : (
                <div style={{ color: '#9CA3AF', fontSize: '11px' }}>Traffic predictive model active</div>
              )}
            </div>
          </div>

          <div className="fp-generated-at">
            Generated: {new Date(forecast.generated_at).toLocaleString('en-IN', {
              month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
            })}
          </div>
        </>
      )}
    </div>
  );
}
