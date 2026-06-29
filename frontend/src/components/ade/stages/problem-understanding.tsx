'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { 
  Target, 
  AlertTriangle, 
  HelpCircle, 
  Award, 
  FileText,
  Hourglass
} from 'lucide-react';

export default function ProblemUnderstanding() {
  const { problemUnderstanding, status } = useDeliberationStore();

  if (!problemUnderstanding) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Loading Problem Understanding metrics...</p>
      </div>
    );
  }

  const { problem, goal, constraints, unknown_information, success_criteria } = problemUnderstanding;

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Introduction Banner */}
      <div className="glass-panel border-l-4 border-[#6c5ce7] p-5 rounded-r-xl rounded-l-md shadow-lg">
        <div className="flex items-start gap-3">
          <FileText className="h-6 w-6 text-[#6c5ce7] flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Deliberation Problem Context</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              Before generating hypotheses, the engine parses user prompts to extract objectives, thresholds, and strict compliance boundaries.
            </p>
          </div>
        </div>
      </div>

      {/* Grid Content */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Core Problem Card */}
        <div className="glass-panel rounded-xl p-5 flex flex-col gap-3 shadow-md hover:border-[#6c5ce7]/30 transition-all duration-300">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/30 pb-2">
            <Target className="h-5 w-5 text-[#6c5ce7]" />
            <h3 className="text-sm font-semibold">Parsed Problem</h3>
          </div>
          <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/50 p-3 rounded-lg border border-[#2d2d5e]/30 flex-1">
            {problem}
          </p>
        </div>

        {/* Goal Card */}
        <div className="glass-panel rounded-xl p-5 flex flex-col gap-3 shadow-md hover:border-[#6c5ce7]/30 transition-all duration-300">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/30 pb-2">
            <Target className="h-5 w-5 text-[#00cec9]" />
            <h3 className="text-sm font-semibold">Ultimate Goal</h3>
          </div>
          <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/50 p-3 rounded-lg border border-[#2d2d5e]/30 flex-1">
            {goal}
          </p>
        </div>

        {/* Constraints Card */}
        <div className="glass-panel rounded-xl p-5 shadow-md hover:border-yellow-500/30 transition-all duration-300">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/30 pb-2 mb-3">
            <AlertTriangle className="h-5 w-5 text-yellow-500" />
            <h3 className="text-sm font-semibold">Strict Boundaries & Constraints</h3>
          </div>
          <ul className="space-y-2.5">
            {constraints.map((c, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-gray-300">
                <span className="h-1.5 w-1.5 rounded-full bg-yellow-500 mt-1.5 flex-shrink-0" />
                <span className="font-mono leading-relaxed">{c}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Success Criteria Card */}
        <div className="glass-panel rounded-xl p-5 shadow-md hover:border-[#00b894]/30 transition-all duration-300">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/30 pb-2 mb-3">
            <Award className="h-5 w-5 text-[#00b894]" />
            <h3 className="text-sm font-semibold">Measurable Success Criteria</h3>
          </div>
          <ul className="space-y-2.5">
            {success_criteria.map((sc, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-gray-300">
                <span className="h-1.5 w-1.5 rounded-full bg-[#00b894] mt-1.5 flex-shrink-0" />
                <span className="font-mono leading-relaxed">{sc}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Unknown Variables Card */}
        <div className="glass-panel rounded-xl p-5 md:col-span-2 shadow-md hover:border-[#6c5ce7]/30 transition-all duration-300">
          <div className="flex items-center gap-2 text-white border-b border-[#2d2d5e]/30 pb-2 mb-3">
            <HelpCircle className="h-5 w-5 text-gray-400" />
            <h3 className="text-sm font-semibold">Identified Unknown Variables</h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {unknown_information.map((unk, i) => (
              <div 
                key={i} 
                className="bg-[#050510]/30 border border-[#2d2d5e]/30 rounded-lg p-3 text-xs text-gray-300 font-mono flex items-start gap-2"
              >
                <HelpCircle className="h-4 w-4 text-gray-500 mt-0.5 flex-shrink-0" />
                <span>{unk}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
