'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { Award, Calendar, AlertOctagon, Info, Download, Hourglass } from 'lucide-react';
import { Button } from '../../ui/button';

export default function FinalOutputView() {
  const { finalOutput, ideas, agents, discussionRounds } = useDeliberationStore();

  if (!finalOutput) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Compiling final decision output metrics...</p>
      </div>
    );
  }

  const getSeverityColor = (sev: 'high' | 'medium' | 'low') => {
    switch (sev) {
      case 'high': return 'bg-red-500/10 text-red-500 border-red-500/20';
      case 'medium': return 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20';
      case 'low': return 'bg-[#00b894]/10 text-[#00b894] border-[#00b894]/20';
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left overflow-y-auto max-h-[85vh] custom-scrollbar">
      {/* Executive Summary Header */}
      <div className="glass-panel border-l-4 border-[#00b894] p-5 rounded-r-xl rounded-l-md shadow-lg flex flex-col sm:flex-row justify-between sm:items-center gap-4">
        <div className="flex items-start gap-3">
          <Award className="h-6 w-6 text-[#00b894] flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Deliberation Decision Published</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              The AI council consensus has generated a finalized, secure, and cost-optimized system architecture.
            </p>
          </div>
        </div>
        <Button className="bg-gradient-to-r from-[#00b894] to-[#00cec9] hover:opacity-90 text-black text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-1.5 self-start sm:self-auto">
          <Download className="h-4 w-4" /> Download Decision Package
        </Button>
      </div>

      {/* Selected solution box */}
      <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md space-y-3">
        <div className="flex justify-between items-start">
          <div>
            <span className="text-[9px] font-mono text-gray-500 block mb-0.5">SELECTED ARCHITECTURE</span>
            <h3 className="text-base font-bold text-white">{finalOutput.selected_solution.title}</h3>
          </div>
          <div className="text-right">
            <span className="text-[9px] font-mono text-gray-500 block mb-0.5">CONSENSUS CONFIDENCE</span>
            <span className="text-sm font-bold text-[#00cec9] font-mono">{Math.round(finalOutput.confidence * 100)}%</span>
          </div>
        </div>
        <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/40 p-3 rounded-lg border border-[#2d2d5e]/15">
          {finalOutput.selected_solution.description}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Implementation Roadmap */}
        <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md space-y-4">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/20 pb-2.5">
            <Calendar className="h-5 w-5 text-[#6c5ce7]" />
            <h3 className="text-sm font-semibold">Implementation Roadmap</h3>
          </div>

          <div className="space-y-4">
            {finalOutput.implementation_plan.map((phase) => (
              <div key={phase.phase} className="flex gap-3 text-xs font-mono relative">
                {/* Timeline dot/connection lines */}
                <div className="flex flex-col items-center flex-shrink-0">
                  <div className="h-5 w-5 rounded-full bg-[#6c5ce7]/10 border border-[#6c5ce7] flex items-center justify-center text-[10px] font-bold text-white font-mono z-10">
                    {phase.phase}
                  </div>
                  <div className="w-0.5 bg-[#2d2d5e]/50 flex-1 my-1" />
                </div>

                <div className="space-y-1.5 flex-1 pb-3">
                  <div className="flex justify-between items-center">
                    <h4 className="font-bold text-gray-200">{phase.title}</h4>
                    <span className="text-[10px] text-[#00cec9] font-semibold">{phase.estimated_effort}</span>
                  </div>
                  <ul className="space-y-1 text-gray-400">
                    {phase.tasks.map((tsk, i) => (
                      <li key={i} className="flex items-start gap-1">
                        <span className="text-[#6c5ce7] font-bold mt-0.5">·</span>
                        <span>{tsk}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Risks & Mitigations Matrix */}
        <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md space-y-4">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/20 pb-2.5">
            <AlertOctagon className="h-5 w-5 text-red-500" />
            <h3 className="text-sm font-semibold">Risks & Mitigation Matrix</h3>
          </div>

          <div className="space-y-3.5">
            {finalOutput.potential_risks.map((item, idx) => (
              <div 
                key={idx} 
                className="bg-[#050510]/30 border border-[#2d2d5e]/20 rounded-lg p-3 text-xs font-mono flex flex-col gap-2"
              >
                <div className="flex justify-between items-center gap-2">
                  <strong className="text-gray-200 line-clamp-1">{item.risk}</strong>
                  <span className={`text-[9px] px-2 py-0.5 rounded border font-bold uppercase tracking-wider ${getSeverityColor(item.severity)}`}>
                    {item.severity}
                  </span>
                </div>
                <div className="text-gray-400 text-[11px] leading-relaxed border-t border-[#2d2d5e]/10 pt-1.5 flex items-start gap-1">
                  <span className="text-[#00b894] font-bold">Mitigation:</span>
                  <span>{item.mitigation}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Deliberation Metrics Footer */}
      <div className="glass-panel rounded-xl p-4 border border-[#2d2d5e]/20 bg-[#14142b]/20 flex flex-wrap gap-6 items-center justify-around text-xs font-mono text-gray-400">
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 text-[#00cec9]" />
          <span>Council Members: <strong className="text-white">{agents.filter(a => a.enabled).length} agents</strong></span>
        </div>
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 text-[#00cec9]" />
          <span>Ideas Synthesized: <strong className="text-white">{ideas.length} ideas</strong></span>
        </div>
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 text-[#00cec9]" />
          <span>Discussion Rounds: <strong className="text-white">{discussionRounds.length} rounds</strong></span>
        </div>
      </div>
    </div>
  );
}
