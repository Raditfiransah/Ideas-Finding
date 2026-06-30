import React from 'react';
import { Database, HardDrive, BarChart3 } from 'lucide-react';

export default function MemoryMetrics({ sessionDetail }) {
  if (!sessionDetail) return null;

  const ideas = sessionDetail.ideas || [];
  const clusters = sessionDetail.clusters || [];
  const totalChars = ideas.reduce((sum, i) => sum + (i.summary?.length || 0) + (i.reasoning?.length || 0), 0);
  
  const metrics = [
    {
      label: 'Knowledge Pool',
      value: `${ideas.length} ideas`,
      sub: `${(totalChars / 1024).toFixed(1)} KB text`,
      icon: <Database size={16} />,
      color: '#6a9bcc'
    },
    {
      label: 'Vector Index',
      value: ideas.length > 0 ? `${ideas.length} vectors` : 'Empty',
      sub: ideas.length > 0 ? `${ideas.length} embeddings` : 'No embeddings',
      icon: <BarChart3 size={16} />,
      color: '#d97757'
    },
    {
      label: 'Session State',
      value: `${clusters.length} clusters`,
      sub: `${sessionDetail.discussions?.length || 0} discussions · ${sessionDetail.fusions?.length || 0} fusions`,
      icon: <HardDrive size={16} />,
      color: '#788c5d'
    }
  ];

  return (
    <div className="memory-metrics">
      <h4 className="metrics-title">Storage Metrics</h4>
      <div className="metrics-grid">
        {metrics.map((m, i) => (
          <div key={i} className="metric-card" style={{ borderLeftColor: m.color }}>
            <div className="metric-icon" style={{ color: m.color }}>{m.icon}</div>
            <div className="metric-info">
              <div className="metric-label">{m.label}</div>
              <div className="metric-value">{m.value}</div>
              <div className="metric-sub">{m.sub}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
