import React from 'react';
import { FileText, AlertTriangle, CheckCircle } from 'lucide-react';

export default function FinalOutputView({ sessionDetail }) {
  if (!sessionDetail) return null;
  const fo = sessionDetail.final_output;

  return (
    <div className="stage-view">
      <h3 className="stage-title">Final Decision</h3>

      {fo ? (
        <>
          <div className="stage-card final-card">
            <div className="stage-card-header">
              <CheckCircle size={18} />
              <span>Executive Summary</span>
            </div>
            <p className="stage-text summary-text">{fo.executive_summary}</p>
          </div>

          <div className="stage-card">
            <div className="stage-card-header">
              <FileText size={18} />
              <span>Implementation Plan</span>
            </div>
            {fo.implementation_plan?.length > 0 ? (
              <div className="impl-phases">
                {fo.implementation_plan.map((p, i) => (
                  <div key={i} className="impl-phase">
                    <div className="impl-phase-header">
                      <span className="impl-phase-num">Phase {p.phase}</span>
                      <span className="impl-phase-timeline">{p.timeline}</span>
                    </div>
                    <ul className="stage-list">
                      {p.deliverables?.map((d, j) => <li key={j}>{d}</li>)}
                    </ul>
                  </div>
                ))}
              </div>
            ) : (
              <div className="stage-empty">No implementation plan available.</div>
            )}
          </div>

          {fo.potential_risks?.length > 0 && (
            <div className="stage-card">
              <div className="stage-card-header">
                <AlertTriangle size={18} />
                <span>Risk Mitigation</span>
              </div>
              {fo.potential_risks.map((r, i) => (
                <div key={i} className="risk-row">
                  <div className="risk-row-header">
                    <span className="risk-name">{r.risk}</span>
                    <span className={`risk-sev ${r.severity?.toLowerCase() || 'medium'}`}>{r.severity}</span>
                  </div>
                  <div className="risk-mitigation">Mitigation: {r.mitigation}</div>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="stage-empty">
          <p>Belum ada keputusan final. Deliberasi masih berlangsung atau belum dimulai.</p>
        </div>
      )}
    </div>
  );
}
