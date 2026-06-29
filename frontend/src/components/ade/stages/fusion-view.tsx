'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { Link, CheckCircle, ShieldAlert, Award, Network, Hourglass } from 'lucide-react';
import { motion } from 'framer-motion';

export default function FusionView() {
  const { fusions, ideas } = useDeliberationStore();

  const getIdeaTitle = (id: string) => {
    return ideas.find(i => i.idea_id === id)?.title || id;
  };

  const getAgentAvatar = (id: string) => {
    const idea = ideas.find(i => i.idea_id === id);
    if (!idea) return '🤖';
    if (idea.agent_type.toLowerCase().includes('analyst')) return '📊';
    if (idea.agent_type.toLowerCase().includes('engineer')) return '👷';
    if (idea.agent_type.toLowerCase().includes('security')) return '🛡️';
    return '💡';
  };

  if (fusions.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Simulating Idea Fusion synthesis logic...</p>
      </div>
    );
  }

  const fusion = fusions[0];

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Banner */}
      <div className="glass-panel border-l-4 border-violet-500 p-5 rounded-r-xl rounded-l-md shadow-lg">
        <div className="flex items-start gap-3">
          <Link className="h-6 w-6 text-violet-500 flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">AI Solution Fusion Synthesis</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              Instead of selecting a single best hypothesis, the engine synthesizes a new hybrid solution by merging complementary components from various clusters.
            </p>
          </div>
        </div>
      </div>

      {/* Interactive Fusion Merge Tree Visualization */}
      <div className="glass-panel rounded-xl p-6 border border-[#2d2d5e]/30 shadow-md relative overflow-hidden flex flex-col items-center bg-[#14142b]/20">
        <div className="text-xs text-gray-400 font-mono mb-6 self-start uppercase tracking-wider">
          Fusion Pipeline Graph
        </div>

        {/* The Source Ideas */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 w-full max-w-2xl relative z-10">
          {fusion.source_ideas.map((ideaId, idx) => (
            <motion.div
              key={ideaId}
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.2 }}
              className="bg-[#050510]/60 border border-[#2d2d5e] p-3 rounded-lg flex items-center gap-2 text-xs"
            >
              <div className="h-6 w-6 rounded-full bg-[#1e1e3f] flex items-center justify-center">
                {getAgentAvatar(ideaId)}
              </div>
              <span className="text-gray-200 font-mono truncate font-medium" title={getIdeaTitle(ideaId)}>
                {getIdeaTitle(ideaId)}
              </span>
            </motion.div>
          ))}
        </div>

        {/* Animated Merging Particle lines */}
        <div className="h-16 w-full max-w-md relative flex items-center justify-center z-10 my-1">
          <svg className="w-full h-full absolute inset-0 pointer-events-none" viewBox="0 0 400 64">
            <path d="M 60 0 L 200 64" stroke="rgba(108, 92, 231, 0.4)" strokeWidth="2" fill="none" />
            <path d="M 200 0 L 200 64" stroke="rgba(108, 92, 231, 0.4)" strokeWidth="2" fill="none" />
            <path d="M 340 0 L 200 64" stroke="rgba(108, 92, 231, 0.4)" strokeWidth="2" fill="none" />
            
            {/* Animated particles */}
            <circle r="3" fill="#00cec9" className="animate-bounce">
              <animateMotion dur="2.5s" repeatCount="indefinite" path="M 60 0 L 200 64" />
            </circle>
            <circle r="3" fill="#6c5ce7" className="animate-ping">
              <animateMotion dur="2s" repeatCount="indefinite" path="M 200 0 L 200 64" />
            </circle>
            <circle r="3" fill="#00cec9" className="animate-bounce">
              <animateMotion dur="2.8s" repeatCount="indefinite" path="M 340 0 L 200 64" />
            </circle>
          </svg>
          <div className="bg-[#6c5ce7]/10 text-[#6c5ce7] text-[10px] font-bold px-2 py-0.5 rounded border border-[#6c5ce7]/20 relative top-3.5 z-20 animate-pulse font-mono">
            SYNTHESIZING...
          </div>
        </div>

        {/* Fused Solution Node */}
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ delay: 0.8 }}
          className="p-4 rounded-xl border border-[#6c5ce7] bg-[#6c5ce7]/10 w-full max-w-sm text-center shadow-[0_0_15px_rgba(108,92,231,0.3)] z-10 relative mt-4"
        >
          <Network className="h-6 w-6 text-[#6c5ce7] mx-auto mb-1 animate-pulse" />
          <h4 className="text-xs font-bold text-white font-mono">{fusion.title}</h4>
          <span className="text-[10px] text-[#00cec9] font-mono font-bold mt-1 inline-block">
            Estimated Confidence: {Math.round(fusion.confidence * 100)}%
          </span>
        </motion.div>
      </div>

      {/* Resulting Solution Detailed Metadata */}
      <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-white mb-1.5">{fusion.title}</h3>
          <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/30 p-3 rounded-lg border border-[#2d2d5e]/15">
            {fusion.description}
          </p>
        </div>

        {/* Dynamic breakdown properties */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Strengths */}
          <div className="space-y-2">
            <h4 className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1.5">
              <Award className="h-4 w-4 text-[#00b894]" /> Core Strengths
            </h4>
            <div className="space-y-1.5">
              {fusion.strengths.map((str, idx) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-gray-300 font-mono">
                  <CheckCircle className="h-3.5 w-3.5 text-[#00b894] flex-shrink-0" />
                  <span>{str}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Weaknesses */}
          <div className="space-y-2">
            <h4 className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1.5">
              <ShieldAlert className="h-4 w-4 text-red-500" /> Residual Risks & Weaknesses
            </h4>
            <div className="space-y-1.5">
              {fusion.weaknesses.map((weak, idx) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-gray-300 font-mono">
                  <ShieldAlert className="h-3.5 w-3.5 text-red-500 flex-shrink-0 animate-pulse" />
                  <span>{weak}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Ingestion how_combined */}
        <div className="border-t border-[#2d2d5e]/20 pt-3">
          <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider block mb-1">
            Integration Synthesis Explanation
          </span>
          <p className="text-xs text-gray-400 font-mono leading-relaxed bg-[#050510]/10 p-2.5 rounded border border-[#2d2d5e]/10">
            {fusion.how_combined}
          </p>
        </div>
      </div>
    </div>
  );
}
