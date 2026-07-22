import { useState, useEffect } from 'react';
import './EnforcementPanel.css';

const PRIORITY_CONFIG = {
  critical: { color: '#E53935', bg: 'rgba(229,57,53,0.1)',  icon: '🚨', label: 'Critical' },
  high:     { color: '#FF7043', bg: 'rgba(255,112,67,0.1)', icon: '🔴', label: 'High'     },
  medium:   { color: '#F5C518', bg: 'rgba(245,197,24,0.1)', icon: '⚠️', label: 'Medium'   },
  low:      { color: '#8BC34A', bg: 'rgba(139,195,74,0.1)', icon: '🟢', label: 'Low'      },
};

const SOURCE_LABELS = {
  traffic:      { icon: '🚗', label: 'Traffic / Vehicles',      color: '#63B3ED' },
  industrial:   { icon: '🏭', label: 'Industrial Emissions',    color: '#FF7043' },
  construction: { icon: '🏗️', label: 'Construction Dust',       color: '#F5C518' },
  burning:      { icon: '🔥', label: 'Waste/Stubble Burning',   color: '#E53935' },
  residential:  { icon: '🏠', label: 'Residential Heating',     color: '#9F7AEA' },
};

const ACTIONS = {
  traffic:      ['Deploy traffic wardens at identified hotspots', 'Issue odd-even vehicle restrictions', 'Inspect high-emission heavy vehicles'],
  industrial:   ['Conduct surprise inspections at flagged industrial units', 'Issue temporary closure notices if violations found', 'Review stack emission records'],
  construction: ['Mandate water sprinkling at flagged sites', 'Issue stop-work notices for uncovered material', 'Check anti-smog nets installation'],
  burning:      ['Deploy patrol teams to GPS-flagged burning locations', 'Issue penalties under CPCB norms', 'Coordinate with revenue dept for stubble management'],
  residential:  ['Distribute clean fuel alternatives in affected wards', 'Awareness campaign in local schools', 'Monitor biomass burning compliance'],
};

function aqiColor(aqi) {
  if (aqi <= 50)  return '#00C896';
  if (aqi <= 100) return '#8BC34A';
  if (aqi <= 200) return '#F5C518';
  if (aqi <= 300) return '#FF7043';
  if (aqi <= 400) return '#E53935';
  return '#880E4F';
}


function EnforcementCard({ item, isExpanded, onToggle }) {
  const cfg = PRIORITY_CONFIG[item.priority];
  const color = aqiColor(item.aqi);

  return (
    <div
      className={`enf-card ${isExpanded ? 'expanded' : ''}`}
      style={{ borderLeftColor: cfg.color }}
    >
      <div className="enf-card-header" onClick={onToggle}>
        <div className="enf-card-left">
          <div className="enf-priority-badge" style={{ color: cfg.color, background: cfg.bg }}>
            {cfg.icon} {cfg.label}
          </div>
          <div className="enf-station-name">{item.station_name}</div>
          <div className="enf-station-meta">{item.city} · {item.ward || 'N/A'}</div>
        </div>
        <div className="enf-card-right">
          <div className="enf-aqi-val" style={{ color }}>
            {Math.round(item.aqi)}
            <span className="enf-aqi-unit">AQI</span>
          </div>
          <div className="enf-score">
            Score: {item.score}
          </div>
          <div className="enf-expand-icon">{isExpanded ? '▲' : '▼'}</div>
        </div>
      </div>

      {/* Source attribution chips */}
      <div className="enf-sources">
        {item.sources.map(src => {
          const s = SOURCE_LABELS[src.type] || { icon: '📍', label: src.type, color: '#9CA3AF' };
          return (
            <div key={src.type} className="enf-source-chip" style={{ borderColor: `${s.color}40`, background: `${s.color}0D` }} title={src.description}>
              <span>{s.icon}</span>
              <span className="enf-source-label" style={{ color: s.color }}>{s.label}</span>
              <span className="enf-confidence">{Math.round(src.confidence)}%</span>
            </div>
          );
        })}
      </div>

      {item.land_use_zone && (
        <div style={{ fontSize: '11px', color: '#9CA3AF', marginTop: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span>🗺️ <strong>GIS Zone:</strong> {item.land_use_zone}</span>
        </div>
      )}

      {/* Expanded Details & Actions */}
      {isExpanded && (
        <div className="enf-actions animate-in">
          <div className="enf-actions-title">📋 Recommended Enforcement Actions & Multi-Modal Evidence</div>
          
          <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px 10px', borderRadius: '6px', marginBottom: '10px', fontSize: '12px', color: '#D1D5DB', borderLeft: '3px solid #3B82F6' }}>
            <strong>Spatial Evidence:</strong> {item.evidence_note}
          </div>

          {item.recommended_actions.map((action, i) => (
            <div key={i} className="enf-action-row">
              <span className="enf-action-num">{i + 1}</span>
              <span>{action}</span>
            </div>
          ))}
          <div className="enf-disclaimer">
            Source attribution is synthesized from CPCB telemetry, GIS land-use zoning, construction site permits, CEMS stack telemetry, and VIIRS thermal satellite imagery.
          </div>
        </div>
      )}
    </div>
  );
}

function SummaryBar({ items }) {
  const counts = { critical: 0, high: 0, medium: 0, low: 0 };
  items.forEach(i => counts[i.priority]++);
  return (
    <div className="enf-summary-bar">
      {Object.entries(PRIORITY_CONFIG).map(([key, cfg]) => (
        counts[key] > 0 && (
          <div key={key} className="enf-summary-pill" style={{ background: cfg.bg, borderColor: `${cfg.color}30`, color: cfg.color }}>
            {cfg.icon} {counts[key]} {cfg.label}
          </div>
        )
      ))}
    </div>
  );
}

export default function EnforcementPanel({ stations = [], city }) {
  const [items, setItems]           = useState([]);
  const [agentLogs, setAgentLogs]   = useState([]);
  const [expandedId, setExpandedId] = useState(null);
  const [filterPriority, setFilter] = useState('all');
  const [loading, setLoading]       = useState(false);

  useEffect(() => {
    async function fetchPlans() {
      if (stations.length === 0) return;
      setLoading(true);
      try {
        const url = city ? `/api/enforcement?city=${city}` : '/api/enforcement';
        const res = await fetch(url);
        const data = await res.json();
        setItems(data.plans || []);
        setAgentLogs(data.agent_logs || []);
        if (data.plans?.length > 0 && !expandedId) setExpandedId(data.plans[0].station_id);
      } catch (err) {
        console.error("Failed to fetch enforcement plans", err);
      } finally {
        setLoading(false);
      }
    }
    fetchPlans();
  }, [city, stations.length]);

  const filtered = filterPriority === 'all'
    ? items
    : items.filter(i => i.priority === filterPriority);

  return (
    <div className="enf-panel">
      <div className="vn-view-header">
        <h1 className="vn-view-title">🚨 Enforcement Intelligence</h1>
        <p className="vn-view-subtitle">
          AI-prioritised hotspot list with source attribution · {city || 'All Cities'}
        </p>
      </div>

      {items.length > 0 && <SummaryBar items={items} />}

      {}
      <div className="enf-filter-tabs">
        {['all', 'critical', 'high', 'medium'].map(f => (
          <button
            key={f}
            className={`enf-filter-btn ${filterPriority === f ? 'active' : ''}`}
            onClick={() => setFilter(f)}
            style={filterPriority === f && f !== 'all' ? {
              color: PRIORITY_CONFIG[f]?.color,
              borderColor: `${PRIORITY_CONFIG[f]?.color}40`,
              background: PRIORITY_CONFIG[f]?.bg,
            } : {}}
          >
            {f === 'all' ? 'All' : PRIORITY_CONFIG[f]?.label}
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <div className="enf-empty">
          {loading || stations.length === 0
            ? '⏳ Coordinator Agent is analyzing CAAQMS telemetry…'
            : '✅ No hotspots above threshold for the selected filter.'}
        </div>
      ) : (
        <div className="enf-list">
          {filtered.map(item => (
            <EnforcementCard
              key={item.station_id}
              item={item}
              isExpanded={expandedId === item.station_id}
              onToggle={() => setExpandedId(expandedId === item.station_id ? null : item.station_id)}
            />
          ))}
        </div>
      )}

      {agentLogs.length > 0 && (
        <div style={{ marginTop: '24px', padding: '16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-lg)', border: '1px solid var(--border-default)' }}>
          <div style={{ fontSize: '11px', fontWeight: 700, color: 'var(--accent)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>🤖</span> Multi-Agent Orchestration Logs
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {agentLogs.map((log, i) => (
              <div key={i} style={{ fontSize: '11px', display: 'flex', gap: '12px' }}>
                <span style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>{log.timestamp}</span>
                <span style={{ color: 'var(--text-secondary)', fontWeight: 600, minWidth: '130px' }}>[{log.agent}]</span>
                <span style={{ color: 'var(--text-primary)' }}>{log.details}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="enf-footer">
        <span>🤖 Powered by Multi-Agent AI (Coordinator → Source Attribution → Enforcement)</span>
      </div>
    </div>
  );
}
