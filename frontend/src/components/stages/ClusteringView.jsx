import React, { useState } from 'react';
import { ChevronRight } from 'lucide-react';

export default function ClusteringView({ sessionDetail, onSelectIdea }) {
  const [expanded, setExpanded] = useState({});
  if (!sessionDetail) return null;
  const clusters = sessionDetail.clusters || [];

  const toggle = (id) => setExpanded(prev => ({ ...prev, [id]: !prev[id] }));

  return (
    <div className="stage-view">
      <h3 className="stage-title">Thematic Clustering</h3>
      
      {clusters.length > 0 ? (
        <div className="clusters-list">
          {clusters.map(cluster => (
            <div key={cluster.id} className="stage-card">
              <div className="cluster-header" onClick={() => toggle(cluster.id)}>
                <div>
                  <h4 className="cluster-name">🗂️ {cluster.name}</h4>
                  <p className="cluster-desc">{cluster.description}</p>
                </div>
                <div className="cluster-meta">
                  <span className="cluster-count">{cluster.idea_ids.length} ideas</span>
                  <span className="cluster-conf">{Math.round(cluster.average_confidence * 100)}% avg</span>
                  <ChevronRight size={16} className={`cluster-chevron ${expanded[cluster.id] ? 'rotated' : ''}`} />
                </div>
              </div>
              
              {expanded[cluster.id] && (
                <div className="cluster-ideas">
                  {cluster.idea_ids.map(id => {
                    const idea = sessionDetail.ideas.find(i => i.id === id);
                    return idea ? (
                      <div key={id} className="cluster-idea-row" onClick={() => onSelectIdea && onSelectIdea(idea)}>
                        <strong>{idea.title}</strong>
                        <span>{Math.round(idea.confidence * 100)}%</span>
                      </div>
                    ) : null;
                  })}
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="stage-empty">
          <p>Belum ada clustering. Menunggu proses Normalizing & Deduplication selesai.</p>
        </div>
      )}
    </div>
  );
}
