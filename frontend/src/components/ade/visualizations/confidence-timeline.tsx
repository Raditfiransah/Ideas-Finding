'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid 
} from 'recharts';
import { TrendingUp, Award, Hourglass } from 'lucide-react';

export default function ConfidenceTimeline() {
  const { confidenceHistory } = useDeliberationStore();

  const formattedData = confidenceHistory.map(pt => ({
    stage: pt.stage,
    confidence: Math.round(pt.confidence * 100),
    reason: pt.reason || 'Deliberation index parsed.'
  }));

  if (confidenceHistory.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-12 gap-3 min-h-[300px]">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Compiling confidence telemetry points...</p>
      </div>
    );
  }

  // Custom Tooltip component for Recharts
  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-[#14142b] border border-[#6c5ce7] rounded-xl p-3.5 shadow-xl max-w-xs text-left font-mono">
          <span className="text-[10px] text-gray-400 block mb-0.5">{data.stage.toUpperCase()} STAGE</span>
          <span className="text-sm font-bold text-[#00cec9]">{payload[0].name}: {data.confidence}%</span>
          <p className="text-xs text-gray-300 leading-relaxed border-t border-[#2d2d5e]/30 pt-1.5 mt-1.5">
            {data.reason}
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md flex flex-col gap-4 text-left">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1.5 mb-1">
            <TrendingUp className="h-4 w-4 text-[#6c5ce7]" /> Consensus Confidence Timeline
          </h3>
          <p className="text-xs text-gray-400 font-mono">
            Track how the overall solution confidence score changes as consensus converges.
          </p>
        </div>
        <div className="text-right">
          <span className="text-[9px] font-mono text-gray-500 block mb-0.5">CURRENT CONFIDENCE</span>
          <span className="text-base font-bold text-[#00cec9] font-mono">
            {formattedData[formattedData.length - 1]?.confidence}%
          </span>
        </div>
      </div>

      {/* Recharts Container */}
      <div className="w-full h-64 mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={formattedData} margin={{ top: 10, right: 20, left: -20, bottom: 0 }}>
            <CartesianGrid stroke="rgba(108, 92, 231, 0.05)" strokeDasharray="3 3" />
            <XAxis 
              dataKey="stage" 
              stroke="rgba(184, 184, 212, 0.4)" 
              fontSize={10} 
              fontFamily="monospace"
              tickLine={false}
              axisLine={false}
            />
            <YAxis 
              domain={[50, 100]}
              stroke="rgba(184, 184, 212, 0.4)" 
              fontSize={10} 
              fontFamily="monospace"
              tickLine={false}
              axisLine={false}
              tickFormatter={(val) => `${val}%`}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ stroke: 'rgba(108, 92, 231, 0.15)', strokeWidth: 2 }} />
            <Line 
              type="monotone" 
              dataKey="confidence" 
              name="Confidence" 
              stroke="#6c5ce7" 
              strokeWidth={3}
              dot={{ r: 5, fill: '#050510', stroke: '#6c5ce7', strokeWidth: 2 }}
              activeDot={{ r: 7, fill: '#00cec9', stroke: '#ffffff', strokeWidth: 2 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Footer descriptor */}
      <div className="flex items-start gap-2 bg-[#1e1e3f]/20 border border-[#2d2d5e]/30 rounded-lg p-3 text-[11px] text-gray-400 font-mono">
        <Award className="h-4 w-4 text-[#00b894] mt-0.5 flex-shrink-0" />
        <p>
          Each peak represents a synthesis checkpoint (Fusion/Evaluation) where candidate reviews align with established success criteria vectors.
        </p>
      </div>
    </div>
  );
}
