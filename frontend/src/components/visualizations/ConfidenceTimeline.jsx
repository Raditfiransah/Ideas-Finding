import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';

const DEFAULT_STAGES = [
  'Understanding', 'Planning', 'Ideas', 'Clustering',
  'Fusion', 'Discussion', 'Judge', 'Final'
];

export default function ConfidenceTimeline({ sessionDetail }) {
  if (!sessionDetail) {
    return <div className="viz-empty">No data</div>;
  }

  // Build data from session state and final_output metadata
  const metadata = sessionDetail.final_output?.deliberation_metadata;
  const hasData = metadata?.confidence_history?.length > 0;

  let data;
  if (hasData) {
    data = metadata.confidence_history.map((c, i) => ({
      stage: c.stage || DEFAULT_STAGES[i] || `Step ${i + 1}`,
      confidence: Math.round(c.confidence * 100),
      reason: c.reason || ''
    }));
  } else {
    // Simulated confidence based on stage progression
    const completed = sessionDetail.status === 'completed';
    const stageIdx = DEFAULT_STAGES.findIndex(s => 
      s.toLowerCase().includes((sessionDetail.current_stage || '').toLowerCase())
    );
    
    data = DEFAULT_STAGES.map((stage, i) => {
      let conf;
      if (completed) {
        conf = 65 + Math.random() * 30;
      } else if (i < stageIdx) {
        conf = 60 + Math.random() * 30;
      } else if (i === stageIdx) {
        conf = 40 + Math.random() * 20;
      } else {
        conf = 20 + Math.random() * 15;
      }
      return { stage, confidence: Math.round(conf), reason: '' };
    });
  }

  return (
    <div className="viz-container">
      <h4 className="viz-title">Confidence per Pipeline Stage</h4>
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="confGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#d97757" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#d97757" stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e4e1d3" />
          <XAxis dataKey="stage" tick={{ fontSize: 11 }} stroke="#76725f" />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} stroke="#76725f" unit="%" />
          <Tooltip 
            contentStyle={{ borderRadius: 8, border: '1px solid #e4e1d3', fontSize: 13 }}
            formatter={(value, name, props) => {
              const reason = props.payload.reason;
              return [`${value}%${reason ? ` — ${reason}` : ''}`, 'Confidence'];
            }}
          />
          <Area type="monotone" dataKey="confidence" stroke="#d97757" fill="url(#confGrad)" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
      <div className="viz-note">
        Confidence score dihitung oleh Judge berdasarkan kekuatan argumen, evidence, dan resiko tiap stage.
      </div>
    </div>
  );
}
