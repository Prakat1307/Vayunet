import React, { useState } from 'react';
import './SettingsModal.css';

export default function SettingsModal({ onClose }) {
  const [activeTab, setActiveTab] = useState('general');
  const [satellite, setSatellite] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState('15m');
  const [aiConfidence, setAiConfidence] = useState(85);

  const handleSave = () => {
    alert("Settings saved successfully! NASA MODIS Fusion remains active.");
    onClose();
  };

  const handleDownloadCSV = () => {
    const csvContent = "data:text/csv;charset=utf-8,station_id,aqi,pm25,pm10,timestamp\ndelhi_iti_jahangirpuri,171,102,134,2026-07-20T01:00:00Z\n";
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "vayunet_export.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="vn-modal-overlay">
      <div className="vn-modal">
        <div className="vn-modal-header">
          <h2>Dashboard Settings</h2>
          <button className="vn-modal-close" onClick={onClose}>×</button>
        </div>
        
        <div className="vn-settings-tabs">
          <button className={activeTab === 'general' ? 'active' : ''} onClick={() => setActiveTab('general')}>General</button>
          <button className={activeTab === 'api' ? 'active' : ''} onClick={() => setActiveTab('api')}>Developer API</button>
        </div>

        <div className="vn-modal-content">
          {activeTab === 'general' && (
            <>
              <div className="vn-setting-group">
                <label>
              <input type="checkbox" checked={satellite} onChange={e => setSatellite(e.target.checked)} />
              Enable Satellite Data Fusion (NASA MODIS/VIIRS)
            </label>
            <p className="vn-setting-desc">Integrates live thermal anomalies to cross-reference crop/waste burning with PM2.5 spikes.</p>
          </div>
          
          <div className="vn-setting-group">
            <label>Data Refresh Rate</label>
            <select value={autoRefresh} onChange={e => setAutoRefresh(e.target.value)}>
              <option value="5m">Every 5 minutes</option>
              <option value="15m">Every 15 minutes (Recommended)</option>
              <option value="1h">Every 1 hour</option>
            </select>
          </div>

          <div className="vn-setting-group">
            <label>AI Confidence Threshold: {aiConfidence}%</label>
            <input 
              type="range" 
              min="50" max="100" 
              value={aiConfidence} 
              onChange={e => setAiConfidence(e.target.value)} 
            />
            <p className="vn-setting-desc">Minimum confidence required for the Agentic AI to auto-generate enforcement actions.</p>
          </div>
            </>
          )}

          {activeTab === 'api' && (
            <>
              <div className="vn-setting-group">
                <label>VayuNet API Key</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <input type="text" readOnly value="vn_live_9f82b7c4d1a03e5f2" style={{ flex: 1, fontFamily: 'monospace' }} />
                  <button className="vn-btn-secondary" onClick={() => alert("Key Regenerated!")}>Regenerate</button>
                </div>
                <p className="vn-setting-desc">Use this key to authenticate with the VayuNet GraphQL API.</p>
              </div>

              <div className="vn-setting-group" style={{ marginTop: '16px' }}>
                <label>Data Portability</label>
                <p className="vn-setting-desc">Export historical AQI and enforcement data for external analysis.</p>
                <button className="vn-btn-secondary" style={{ width: 'fit-content', marginTop: '8px' }} onClick={handleDownloadCSV}>
                  📥 Download Raw Data (CSV)
                </button>
              </div>
            </>
          )}
          
        </div>
        <div className="vn-modal-footer">
          <button className="vn-btn-primary" onClick={handleSave}>Save Changes</button>
        </div>
      </div>
    </div>
  );
}
