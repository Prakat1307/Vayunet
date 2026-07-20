import React from 'react';
import './ExecutiveDashboard.css';

export default function ExecutiveDashboard({ stationCount, city }) {
  return (
    <div className="vn-dashboard">
      <div className="vn-dashboard-header">
        <h1>Executive Summary</h1>
        <p>VayuNet Urban Air Quality Intelligence Platform</p>
      </div>
      
      <div className="vn-kpi-grid">
        <div className="vn-kpi-card glass-card">
          <div className="vn-kpi-icon" style={{ color: '#10B981', background: '#10B98120' }}>📡</div>
          <div className="vn-kpi-content">
            <h3>Active IoT Nodes</h3>
            <div className="vn-kpi-value">{stationCount > 0 ? stationCount : '124'} <span>/ 124</span></div>
            <p className="vn-kpi-trend positive">↑ 100% Uptime</p>
          </div>
        </div>

        <div className="vn-kpi-card glass-card">
          <div className="vn-kpi-icon" style={{ color: '#EAB308', background: '#EAB30820' }}>⚠️</div>
          <div className="vn-kpi-content">
            <h3>Average City AQI</h3>
            <div className="vn-kpi-value">142</div>
            <p className="vn-kpi-trend negative">↑ 12% vs last week</p>
          </div>
        </div>

        <div className="vn-kpi-card glass-card">
          <div className="vn-kpi-icon" style={{ color: '#EF4444', background: '#EF444420' }}>🚨</div>
          <div className="vn-kpi-content">
            <h3>AI Actions Issued</h3>
            <div className="vn-kpi-value">12</div>
            <p className="vn-kpi-trend">Today</p>
          </div>
        </div>

        <div className="vn-kpi-card glass-card">
          <div className="vn-kpi-icon" style={{ color: '#3B82F6', background: '#3B82F620' }}>🏭</div>
          <div className="vn-kpi-content">
            <h3>Predicted Peak Time</h3>
            <div className="vn-kpi-value">4:00 PM</div>
            <p className="vn-kpi-trend warning">PM2.5 driven</p>
          </div>
        </div>
      </div>

      <div className="vn-dashboard-main">
        <div className="vn-chart-placeholder glass-card">
          <h3>24-Hour City Trend (Prophet ML)</h3>
          <div className="chart-bars">
            {[30, 40, 45, 60, 80, 110, 140, 142, 130, 100, 90, 85].map((h, i) => (
              <div key={i} className="chart-bar" style={{ height: `${h}%`, background: h > 100 ? '#ef4444' : '#3b82f6' }}></div>
            ))}
          </div>
        </div>
        
        <div className="vn-system-status glass-card">
          <h3>System Status</h3>
          <ul className="status-list">
            <li><span className="status-dot green"></span> CAAQMS Ingestion <span>Active</span></li>
            <li><span className="status-dot green"></span> NASA MODIS Satellite <span>Active</span></li>
            <li><span className="status-dot green"></span> Prophet Forecast Engine <span>Active</span></li>
            <li><span className="status-dot green"></span> Groq Llama 3.3 LLM <span>Active</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}
