'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { Scale, Check, X, Award, ShieldAlert, Sliders, Hourglass } from 'lucide-react';

export default function JudgeView() {
  const { judgeCandidates, finalOutput } = useDeliberationStore();

  if (judgeCandidates.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Awaiting judge evaluation results...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Banner */}
      <div className="glass-panel border-l-4 border-[#6c5ce7] p-5 rounded-r-xl rounded-l-md shadow-lg flex-shrink-0">
        <div className="flex items-start gap-3">
          <Scale className="h-6 w-6 text-[#6c5ce7] flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Judge Final Evaluation</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              The Judge agent weighs final consensus solutions. The Judge does not read raw transcripts, focusing purely on candidate specs and criteria compliance.
            </p>
          </div>
        </div>
      </div>

      {/* Candidates Side-by-Side Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {judgeCandidates.map((cand, idx) => {
          const isSelected = finalOutput && finalOutput.selected_solution.title.toLowerCase().includes(cand.title.split(' ')[0].toLowerCase());
          
          return (
            <div
              key={cand.candidate_id}
              className={`glass-panel rounded-xl p-5 border relative overflow-hidden flex flex-col justify-between shadow-md transition-all duration-300 ${
                isSelected
                  ? 'border-[#00b894] bg-[#00b894]/5 shadow-[0_0_12px_rgba(0,184,148,0.2)]'
                  : 'border-[#2d2d5e]/30'
              }`}
            >
              {/* Selected Banner Badge */}
              {isSelected && (
                <div className="absolute right-0 top-0 bg-[#00b894] text-black font-mono font-bold text-[9px] px-3.5 py-1 uppercase tracking-wider rounded-bl-lg flex items-center gap-1 shadow-sm">
                  <Check className="h-3 w-3 stroke-[3px]" /> Selected Best
                </div>
              )}

              <div className="space-y-4">
                {/* Title */}
                <div>
                  <span className="text-[9px] font-mono text-gray-500 block mb-1">CANDIDATE {idx + 1}</span>
                  <h3 className="text-sm font-bold text-white pr-20">{cand.title}</h3>
                  <span className="text-xs text-[#00cec9] font-bold font-mono mt-1 block">
                    Confidence Index: {Math.round(cand.confidence * 100)}%
                  </span>
                </div>

                {/* Strengths */}
                <div className="space-y-1.5">
                  <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                    <Award className="h-3.5 w-3.5 text-[#00b894]" /> Strengths
                  </span>
                  <div className="space-y-1">
                    {cand.strengths.map((str, i) => (
                      <div key={i} className="flex items-center gap-1.5 text-xs text-gray-300 font-mono">
                        <Check className="h-3.5 w-3.5 text-[#00b894] flex-shrink-0" />
                        <span>{str}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Weaknesses */}
                {cand.weaknesses && cand.weaknesses.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                      <ShieldAlert className="h-3.5 w-3.5 text-red-500" /> Weaknesses
                    </span>
                    <div className="space-y-1">
                      {cand.weaknesses.map((weak, i) => (
                        <div key={i} className="flex items-center gap-1.5 text-xs text-gray-300 font-mono">
                          <X className="h-3.5 w-3.5 text-red-500 flex-shrink-0" />
                          <span>{weak}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Trade-offs */}
                {cand.tradeoffs && cand.tradeoffs.length > 0 && (
                  <div className="space-y-1.5 border-t border-[#2d2d5e]/20 pt-2.5">
                    <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                      <Sliders className="h-3.5 w-3.5 text-[#6c5ce7]" /> Critical Trade-offs
                    </span>
                    <div className="space-y-1">
                      {cand.tradeoffs.map((td, i) => (
                        <p key={i} className="text-xs text-gray-400 font-mono leading-relaxed bg-[#050510]/30 p-2.5 rounded border border-[#2d2d5e]/10">
                          {td}
                        </p>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected solution detail summary */}
      {finalOutput && (
        <div className="glass-panel rounded-xl p-5 border border-[#00b894]/30 bg-[#00b894]/5 shadow-md space-y-4">
          <div>
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Selected Judge Reasoning</h3>
            <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/40 p-3.5 rounded-lg border border-[#2d2d5e]/25">
              {finalOutput.reason}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-t border-[#2d2d5e]/20 pt-3 text-xs font-mono text-gray-400">
            <div>
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider block mb-1">
                Alternatives Considered
              </span>
              {finalOutput.alternative_solutions.map((alt, i) => (
                <div key={i} className="bg-[#050510]/20 p-2.5 rounded border border-[#2d2d5e]/10 mb-2">
                  <strong className="text-gray-300 block mb-0.5">{alt.title}</strong>
                  <span className="text-[11px] leading-relaxed block text-gray-500">{alt.reason_not_selected}</span>
                </div>
              ))}
            </div>

            <div>
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider block mb-1">
                Accepted Design Trade-offs
              </span>
              <ul className="space-y-1">
                {finalOutput.tradeoffs.map((td, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-gray-300">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#6c5ce7] mt-1.5 flex-shrink-0" />
                    <span>{td}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
