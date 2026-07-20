import { useState, useEffect } from 'react';
import { jsPDF } from 'jspdf';
import html2canvas from 'html2canvas';
import './AdvisoryPanel.css';

const RISK_CONFIG = {
  low:      { color: '#009865', bg: 'rgba(0,152,101,0.12)',  label: 'Low Risk',    icon: '✅' },
  moderate: { color: '#E6C200', bg: 'rgba(230,194,0,0.12)',  label: 'Moderate Risk', icon: '⚠️' },
  high:     { color: '#FF7E00', bg: 'rgba(255,126,0,0.12)',  label: 'High Risk',   icon: '🔴' },
  severe:   { color: '#7E0023', bg: 'rgba(126,0,35,0.12)',   label: 'Severe Risk', icon: '🚨' },
};

const CONTEXT_ICONS = {
  school_nearby:     { icon: '🏫', label: 'School Nearby' },
  hospital_nearby:   { icon: '🏥', label: 'Hospital Nearby' },
  outdoor_workers:   { icon: '👷', label: 'Outdoor Workers' },
};

const LANGUAGE_OPTIONS = [
  { code: 'en',   label: 'English',  nativeLabel: 'English' },
  { code: 'ta',   label: 'Tamil',    nativeLabel: 'தமிழ்' },
  { code: 'kn',   label: 'Kannada',  nativeLabel: 'ಕನ್ನಡ' },
  { code: 'hi',   label: 'Hindi',    nativeLabel: 'हिंदी' },
];

function WardSelector({ wards, selectedWard, onSelect }) {
  if (!wards || wards.length === 0) return null;
  return (
    <div className="ward-selector">
      <label className="ap-section-label">Select Ward</label>
      <div className="ward-chips">
        {wards.map(w => (
          <button
            key={w.ward_id}
            className={`ward-chip ${selectedWard?.ward_id === w.ward_id ? 'active' : ''}`}
            onClick={() => onSelect(w)}
          >
            <span className="ward-chip-name">{w.name}</span>
            <span className="ward-chip-aqi" style={{
              color: getAQIColor(w.avg_aqi)
            }}>{Math.round(w.avg_aqi)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function getAQIColor(aqi) {
  if (aqi <= 50)  return '#009865';
  if (aqi <= 100) return '#93C572';
  if (aqi <= 200) return '#E6C200';
  if (aqi <= 300) return '#FF7E00';
  if (aqi <= 400) return '#FF0000';
  return '#7E0023';
}

function ContextFlags({ flags }) {
  if (!flags || flags.length === 0) return null;
  return (
    <div className="context-flags">
      {flags.map(flag => {
        const cfg = CONTEXT_ICONS[flag];
        if (!cfg) return null;
        return (
          <div key={flag} className="context-flag-chip">
            <span>{cfg.icon}</span>
            <span>{cfg.label}</span>
          </div>
        );
      })}
    </div>
  );
}

export default function AdvisoryPanel({ city }) {
  const [wards, setWards] = useState([]);
  const [selectedWard, setSelectedWard] = useState(null);
  const [advisory, setAdvisory] = useState(null);
  const [language, setLanguage] = useState('en');
  const [apiLang, setApiLang] = useState('ta'); // language sent to backend
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);
  const [exporting, setExporting] = useState(false);

  const handleExportPDF = async () => {
    setExporting(true);
    const element = document.getElementById('advisory-export-area');
    if (!element) {
      setExporting(false);
      return;
    }
    try {
      const canvas = await html2canvas(element, { scale: 2, backgroundColor: '#0f172a' });
      const imgData = canvas.toDataURL('image/png');
      const pdf = new jsPDF('p', 'mm', 'a4');
      const pdfWidth = pdf.internal.pageSize.getWidth();
      const pdfHeight = (canvas.height * pdfWidth) / canvas.width;
      
      pdf.setFontSize(16);
      pdf.setTextColor(40);
      pdf.text(`VayuNet Health Advisory - ${advisory?.ward || selectedWard?.name}`, 10, 15);
      pdf.setFontSize(10);
      pdf.setTextColor(100);
      pdf.text(`Generated automatically by Agentic AI: ${new Date().toLocaleString()}`, 10, 22);
      
      pdf.addImage(imgData, 'PNG', 10, 30, pdfWidth - 20, pdfHeight - (20 * canvas.height / canvas.width));
      pdf.save(`VayuNet_Advisory_${selectedWard?.name}.pdf`);
    } catch (e) {
      console.error("PDF Export failed", e);
    } finally {
      setExporting(false);
    }
  };

  useEffect(() => {
    const url = city ? `/api/wards?city=${city}` : '/api/wards';
    setLoading(true);
    fetch(url)
      .then(r => r.json())
      .then(d => {
        const sorted = Array.isArray(d) ? [...d].sort((a, b) => b.avg_aqi - a.avg_aqi) : [];
        setWards(sorted);
        if (sorted.length > 0 && !selectedWard) setSelectedWard(sorted[0]);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [city]);

  useEffect(() => {
    if (!selectedWard) return;
    setGenerating(true);
    setError(null);
    fetch(`/api/advisory/${selectedWard.ward_id}?language=${apiLang}`)
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(d => { setAdvisory(d); setGenerating(false); })
      .catch(e => { setError(e.message); setGenerating(false); });
  }, [selectedWard?.ward_id, apiLang]);

  const handleLangToggle = (code) => {
    setLanguage(code);
    if (code !== 'en') setApiLang(code);
  };

  const riskCfg = advisory ? RISK_CONFIG[advisory.risk_level] || RISK_CONFIG.moderate : null;
  const advisoryText = advisory
    ? (language === 'en' ? advisory.advisory?.en : advisory.advisory?.regional) || advisory.advisory?.en
    : null;

  return (
    <div className="advisory-panel">
      <div className="ap-header">
        <h2 className="ap-title">Health Advisory</h2>
        <p className="ap-subtitle">AI-Generated · Powered by Groq Llama 3.3</p>
      </div>

      {}
      <div className="ap-controls" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <div className="lang-toggle" style={{ margin: 0 }}>
          {LANGUAGE_OPTIONS.map(opt => (
            <button
              key={opt.code}
              id={`lang-btn-${opt.code}`}
              className={`lang-btn ${language === opt.code ? 'active' : ''}`}
              onClick={() => handleLangToggle(opt.code)}
              title={opt.label}
            >
              <span className="lang-native">{opt.nativeLabel}</span>
            </button>
          ))}
        </div>
        <button 
          className="lang-btn" 
          onClick={handleExportPDF} 
          disabled={exporting || !selectedWard || generating}
          style={{ display: 'flex', gap: '6px', alignItems: 'center', background: '#3b82f620', color: '#60a5fa', borderColor: '#3b82f640' }}
        >
          <span>📄</span> {exporting ? 'Exporting...' : 'Export PDF'}
        </button>
      </div>

      {}
      {loading ? (
        <div className="ap-skeleton">
          <div className="skeleton" style={{ height: 36, borderRadius: 8 }} />
        </div>
      ) : (
        <WardSelector wards={wards} selectedWard={selectedWard} onSelect={setSelectedWard} />
      )}

      {}
      {selectedWard && (
        <div id="advisory-export-area" className="advisory-card glass-card" style={{
          borderColor: riskCfg ? riskCfg.color + '40' : 'var(--border-medium)',
          background: riskCfg ? riskCfg.bg : 'var(--bg-glass)',
        }}>
          {}
          {riskCfg && (
            <div className="ac-risk-row">
              <span className="ac-risk-icon">{riskCfg.icon}</span>
              <div>
                <div className="ac-risk-label" style={{ color: riskCfg.color }}>{riskCfg.label}</div>
                <div className="ac-ward-name">{advisory?.ward}</div>
              </div>
              <div className="ac-aqi-display" style={{ color: riskCfg.color }}>
                <span className="ac-aqi-val">{Math.round(advisory?.current_aqi || 0)}</span>
                <span className="ac-aqi-unit">AQI</span>
              </div>
            </div>
          )}

          {}
          {advisory && advisory.forecast_peak_aqi > advisory.current_aqi + 10 && (
            <div className="ac-forecast-alert">
              <span>⬆️</span>
              <span>
                AQI may peak at <strong style={{ color: getAQIColor(advisory.forecast_peak_aqi) }}>
                  {Math.round(advisory.forecast_peak_aqi)}
                </strong> in the next 24 hours
              </span>
            </div>
          )}

          {}
          <ContextFlags flags={advisory?.context_flags || selectedWard?.context_flags} />

          {}
          <div className="ac-advisory-text">
            {generating ? (
              <div className="ac-generating">
                <div className="ac-spinner" />
                <span>Generating advisory with Groq…</span>
              </div>
            ) : error ? (
              <div className="ac-error">⚠️ {error}</div>
            ) : advisoryText ? (
              <p className={`ac-text ${language !== 'en' ? 'regional-text' : ''}`}>
                {advisoryText}
              </p>
            ) : (
              <div className="skeleton" style={{ height: 60 }} />
            )}
          </div>

          {}
          <div className="ac-grounding">
            <span className="ac-grounding-icon">⚡</span>
            <span>Generated in real-time via Groq Llama 3.3 Multi-lingual Generation</span>
          </div>
        </div>
      )}

      {}
      {wards.length > 0 && (
        <div className="ward-summary">
          <div className="ap-section-label">All Wards — {city || 'All Cities'}</div>
          {wards.map(w => (
            <div
              key={w.ward_id}
              className={`ward-row ${selectedWard?.ward_id === w.ward_id ? 'active' : ''}`}
              onClick={() => setSelectedWard(w)}
            >
              <div className="wr-indicator" style={{ background: getAQIColor(w.avg_aqi) }} />
              <span className="wr-name">{w.name}</span>
              <span className="wr-aqi" style={{ color: getAQIColor(w.avg_aqi) }}>
                {Math.round(w.avg_aqi)}
              </span>
              <span className="wr-cat">{w.category}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
