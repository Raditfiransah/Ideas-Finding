import React from 'react';
import { HelpCircle, Lightbulb, AlertTriangle, CheckCircle } from 'lucide-react';

export default function ProblemUnderstanding({ sessionDetail }) {
  if (!sessionDetail) return null;
  const pu = sessionDetail.problem_understanding;

  return (
    <div className="stage-view">
      <h3 className="stage-title">Problem Understanding</h3>
      
      <div className="stage-card">
        <div className="stage-card-header">
          <HelpCircle size={18} />
          <span>User Prompt</span>
        </div>
        <p className="stage-text">{sessionDetail.user_prompt}</p>
      </div>

      {pu ? (
        <>
          <div className="stage-card">
            <div className="stage-card-header">
              <Lightbulb size={18} />
              <span>Goal</span>
            </div>
            <p className="stage-text">{pu.goal}</p>
          </div>

          {pu.constraints?.length > 0 && (
            <div className="stage-card">
              <div className="stage-card-header">
                <AlertTriangle size={18} />
                <span>Constraints ({pu.constraints.length})</span>
              </div>
              <ul className="stage-list">
                {pu.constraints.map((c, i) => <li key={i}>{c}</li>)}
              </ul>
            </div>
          )}

          {pu.success_criteria?.length > 0 && (
            <div className="stage-card">
              <div className="stage-card-header">
                <CheckCircle size={18} />
                <span>Success Criteria</span>
              </div>
              <ul className="stage-list">
                {pu.success_criteria.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
        </>
      ) : (
        <div className="stage-empty">
          <p>Problem understanding belum tersedia. Menunggu proses analisis oleh Moderator Agent...</p>
        </div>
      )}
    </div>
  );
}
