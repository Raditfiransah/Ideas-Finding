import React from 'react';
import { Cpu, CheckCircle, Clock } from 'lucide-react';

export default function IdeaGeneration({ sessionDetail, agentStatuses, onSelectIdea }) {
  if (!sessionDetail) return null;
  const isRunning = sessionDetail.status === 'running';
  const ideas = sessionDetail.ideas || [];

  return (
    <div className="stage-view">
      <h3 className="stage-title">Idea Generation</h3>
      
      {isRunning && (
        <div className="stage-card">
          <div className="stage-card-header">
            <Cpu size={18} />
            <span>Agent Status — Real-time</span>
          </div>
          <div className="agents-mini-grid">
            {Object.entries(agentStatuses).map(([agentId, data]) => (
              <div key={agentId} className="agent-mini-card">
                <div className="agent-mini-header">
                  <span className="agent-mini-name">{agentId}</span>
                  <span className={`agent-mini-badge ${data.status}`}>
                    {data.status === 'done' ? <CheckCircle size={12} /> : <Clock size={12} />}
                    {data.status}
                  </span>
                </div>
                <div className="agent-mini-bar">
                  <div className="agent-mini-fill" style={{ width: `${data.progress * 100}%` }} />
                </div>
                <div className="agent-mini-msg">{data.message}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {ideas.length > 0 ? (
        <div className="ideas-stream">
          <div className="stage-card-header" style={{ marginBottom: 12 }}>
            <span>Generated Ideas ({ideas.length})</span>
          </div>
          <div className="ideas-grid">
            {ideas.map(idea => (
              <div key={idea.id} className="idea-card" onClick={() => onSelectIdea && onSelectIdea(idea)}>
                <div className="idea-header">
                  <span className="idea-agent-badge">{idea.agent_type}</span>
                  <span className="idea-conf-badge">{Math.round(idea.confidence * 100)}%</span>
                </div>
                <div className="idea-title">{idea.title}</div>
                <div className="idea-summary">{idea.summary}</div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="stage-empty">
          <p>Belum ada ide yang dihasilkan. Agent sedang merumuskan solusi...</p>
        </div>
      )}
    </div>
  );
}
