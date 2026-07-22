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
  const [vulnerabilityData, setVulnerabilityData] = useState(null);
  const [broadcastData, setBroadcastData] = useState(null);
  const [activeChannel, setActiveChannel] = useState('mobile_push');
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

    // Fetch health advisory text
    fetch(`/api/advisory/${selectedWard.ward_id}?language=${apiLang}`)
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(d => { setAdvisory(d); setGenerating(false); })
      .catch(e => { setError(e.message); setGenerating(false); });

    // Fetch ward vulnerability census
    fetch(`/api/vulnerability/ward?ward_id=${selectedWard.ward_id}&aqi=${selectedWard.avg_aqi || 180}`)
      .then(r => r.json())
      .then(d => setVulnerabilityData(d))
      .catch(e => console.error("Vulnerability fetch failed", e));

    // Fetch multi-channel broadcast dissemination payload
    fetch(`/api/advisory/broadcast?ward_id=${selectedWard.ward_id}&language=${apiLang}`)
      .then(r => r.json())
      .then(d => setBroadcastData(d))
      .catch(e => console.error("Broadcast fetch failed", e));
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

          <ContextFlags flags={advisory?.context_flags || selectedWard?.context_flags} />

          {/* Advisory Text */}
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

          <div className="ac-grounding">
            <span className="ac-grounding-icon">⚡</span>
            <span>Generated in real-time via Groq Llama 3.3 Multi-lingual Generation</span>
          </div>
        </div>
      )}

      {/* Ward Population Vulnerability Census Breakdown */}
      {vulnerabilityData && (
        <div className="glass-card" style={{ padding: '14px', borderRadius: '12px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '13px', fontWeight: 700, color: '#F3F4F6', display: 'flex', alignItems: 'center', gap: '6px' }}>
              👥 Ward Population Vulnerability Census
            </span>
            <span style={{ fontSize: '11px', fontWeight: 700, color: vulnerabilityData.vulnerability_score > 70 ? '#EF4444' : '#F5C518', background: 'rgba(239,68,68,0.1)', padding: '2px 8px', borderRadius: '4px' }}>
              Score: {vulnerabilityData.vulnerability_score} / 100 ({vulnerabilityData.risk_category})
            </span>
          </div>
          
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '8px', marginBottom: '8px' }}>
            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#9CA3AF' }}>Senior Citizens (65+)</div>
              <div style={{ fontSize: '15px', fontWeight: 700, color: '#F3F4F6', fontFamily: 'var(--font-mono)' }}>
                {vulnerabilityData.demographics.elderly_65plus.toLocaleString()}
              </div>
            </div>
            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#9CA3AF' }}>School Children</div>
              <div style={{ fontSize: '15px', fontWeight: '700', color: '#F3F4F6', fontFamily: 'var(--font-mono)' }}>
                {vulnerabilityData.demographics.school_children.toLocaleString()}
              </div>
            </div>
            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#9CA3AF' }}>Outdoor Workers</div>
              <div style={{ fontSize: '15px', fontWeight: 700, color: '#F3F4F6', fontFamily: 'var(--font-mono)' }}>
                {vulnerabilityData.demographics.outdoor_workers.toLocaleString()}
              </div>
            </div>
            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#9CA3AF' }}>Hospital Beds</div>
              <div style={{ fontSize: '15px', fontWeight: 700, color: '#6EE7B7', fontFamily: 'var(--font-mono)' }}>
                {vulnerabilityData.demographics.hospital_beds.toLocaleString()}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Multi-Channel Push Dissemination Simulator */}
      {broadcastData && (
        <div className="glass-card" style={{ padding: '14px', borderRadius: '12px' }}>
          <div style={{ fontSize: '13px', fontWeight: 700, color: '#F3F4F6', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span>📡 Multi-Channel Dissemination Broadcast Simulator</span>
            <span style={{ fontSize: '10px', color: '#10B981', background: 'rgba(16,185,129,0.1)', padding: '2px 6px', borderRadius: '4px' }}>Live Automated Channels</span>
          </div>

          <div style={{ display: 'flex', gap: '6px', marginBottom: '10px' }}>
            {['mobile_push', 'vms_display', 'ivr_voice_script'].map(channelKey => (
              <button
                key={channelKey}
                onClick={() => setActiveChannel(channelKey)}
                style={{
                  flex: 1,
                  padding: '6px 8px',
                  fontSize: '11px',
                  fontWeight: 600,
                  borderRadius: '6px',
                  border: '1px solid',
                  borderColor: activeChannel === channelKey ? '#3B82F6' : '#374151',
                  background: activeChannel === channelKey ? 'rgba(59,130,246,0.2)' : 'rgba(255,255,255,0.03)',
                  color: activeChannel === channelKey ? '#60A5FA' : '#9CA3AF'
                }}
              >
                {channelKey === 'mobile_push' && '📱 Mobile Push'}
                {channelKey === 'vms_display' && '📺 Roadside VMS'}
                {channelKey === 'ivr_voice_script' && '📞 IVR Voice Call'}
              </button>
            ))}
          </div>

          <div style={{ background: '#0F172A', padding: '12px', borderRadius: '8px', border: '1px solid #1E293B' }}>
            {activeChannel === 'mobile_push' && (
              <div>
                <div style={{ fontSize: '11px', color: '#3B82F6', fontWeight: 700, marginBottom: '2px' }}>
                  {broadcastData.channels.mobile_push.title}
                </div>
                <div style={{ fontSize: '12px', color: '#E2E8F0', lineHeight: 1.5 }}>
                  {broadcastData.channels.mobile_push.body}
                </div>
                <div style={{ fontSize: '10px', color: '#10B981', marginTop: '6px', fontWeight: 600 }}>
                  CTA: {broadcastData.channels.mobile_push.action_label}
                </div>
              </div>
            )}

            {activeChannel === 'vms_display' && (
              <div style={{ background: broadcastData.channels.vms_display.bg_color, color: '#FFF', padding: '10px', borderRadius: '6px', fontFamily: 'monospace', fontWeight: 700, textAlign: 'center' }}>
                <div style={{ fontSize: '14px', letterSpacing: '1px' }}>{broadcastData.channels.vms_display.line1}</div>
                <div style={{ fontSize: '12px', marginTop: '4px', color: '#FDE047' }}>{broadcastData.channels.vms_display.line2}</div>
              </div>
            )}

            {activeChannel === 'ivr_voice_script' && (
              <div style={{ fontSize: '12px', color: '#E2E8F0', lineHeight: 1.6 }}>
                <div style={{ color: '#F5C518', fontSize: '11px', fontWeight: 700, marginBottom: '4px' }}>
                  📞 {broadcastData.channels.ivr_voice_script.call_greeting}
                </div>
                <div>"{broadcastData.channels.ivr_voice_script.voice_transcript}"</div>
              </div>
            )}
          </div>
        </div>
      )}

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
