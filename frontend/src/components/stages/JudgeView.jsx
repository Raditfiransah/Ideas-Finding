import React from 'react';
import { Award, XCircle } from 'lucide-react';

export default function JudgeView({ sessionDetail }) {
  if (!sessionDetail) return null;
  const fo = sessionDetail.final_output;

  return (
    <div className="stage-view">
      <h3 className="stage-title">Judge Evaluation</h3>

      {fo ? (
        <>
          <div className="stage-card judge-selected">
            <div className="stage-card-header">
              <Award size={18} />
              <span>Selected Solution</span>
            </div>
            <h4 className="judge-title">{fo.selected_solution?.title}</h4>
            <div className="judge-confidence">
              Confidence: <strong>{Math.round(fo.confidence * 100)}%</strong>
            </div>
            <p className="stage-text">{fo.reason}</p>
            
            {fo.strengths?.length > 0 && (
              <div className="judge-aspects">
                <div className="judge-aspect-label">Strengths</div>
                <ul className="stage-list">
                  {fo.strengths.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              </div>
            )}
            {fo.weaknesses?.length > 0 && (
              <div className="judge-aspects">
                <div className="judge-aspect-label warn">Weaknesses</div>
                <ul className="stage-list warn">
                  {fo.weaknesses.map((w, i) => <li key={i}>{w}</li>)}
                </ul>
              </div>
            )}
          </div>

          {fo.alternative_solutions?.length > 0 && (
            <div className="stage-card">
              <div className="stage-card-header">
                <XCircle size={18} />
                <span>Rejected Alternatives</span>
              </div>
              {fo.alternative_solutions.map((alt, i) => (
                <div key={i} className="alt-row">
                  <div className="alt-title">{alt.title || alt}</div>
                  <div className="alt-reason">{alt.reason_not_selected || 'Not selected'}</div>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="stage-empty">
          <p>Menunggu Judge Agent mengevaluasi kandidat solusi...</p>
        </div>
      )}
    </div>
  );
}
