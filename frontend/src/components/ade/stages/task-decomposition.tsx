'use client';

import React from 'react';
import { useDeliberationStore } from '../../../store/use-deliberation-store';
import { Network, Bot, Hourglass } from 'lucide-react';

export default function TaskDecomposition() {
  const { subproblems, agents } = useDeliberationStore();

  if (subproblems.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Loading Task Decomposition hierarchy...</p>
      </div>
    );
  }

  // Find agent avatar by name/type
  const getAgentAvatar = (name: string) => {
    const ag = agents.find(a => a.name.toLowerCase().includes(name.toLowerCase()) || name.toLowerCase().includes(a.name.toLowerCase()));
    return ag ? ag.avatar : '🤖';
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Banner */}
      <div className="glass-panel border-l-4 border-[#00cec9] p-5 rounded-r-xl rounded-l-md shadow-lg">
        <div className="flex items-start gap-3">
          <Network className="h-6 w-6 text-[#00cec9] flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Task Decomposition Graph</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              The engine breaks down complex requests into independent, modular subproblems. Each subproblem is allocated to a subset of specialized agents.
            </p>
          </div>
        </div>
      </div>

      {/* Decomposition Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 relative">
        {/* Horizontal decorative grid connection line */}
        <div className="absolute top-1/2 left-0 right-0 h-0.5 bg-gradient-to-r from-[#6c5ce7]/10 to-[#00cec9]/10 hidden md:block -z-10" />

        {subproblems.map((sub, i) => (
          <div
            key={sub.id}
            className="glass-panel rounded-xl p-5 flex flex-col gap-4 shadow-md border hover:border-[#00cec9]/30 transition-all duration-300 group"
          >
            {/* Header */}
            <div className="flex justify-between items-start border-b border-[#2d2d5e]/30 pb-2">
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-mono bg-[#00cec9]/10 text-[#00cec9] px-2 py-0.5 rounded border border-[#00cec9]/20 font-bold">
                  {sub.id.toUpperCase()}
                </span>
                <h3 className="text-sm font-semibold text-white group-hover:text-[#00cec9] transition-all">
                  {sub.title}
                </h3>
              </div>
              <span className="text-xs text-gray-500 font-mono">Module #{i + 1}</span>
            </div>

            {/* Description */}
            <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/30 p-3 rounded-lg border border-[#2d2d5e]/20 flex-1">
              {sub.description}
            </p>

            {/* Suggested Agents */}
            <div className="space-y-2">
              <h4 className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <Bot className="h-3.5 w-3.5" /> Allocated Expert Agents
              </h4>
              <div className="flex flex-wrap gap-2">
                {sub.suggested_agents.map((agentName) => (
                  <div
                    key={agentName}
                    className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#1e1e3f]/60 border border-[#2d2d5e] text-xs text-gray-200"
                  >
                    <span className="text-sm leading-none">{getAgentAvatar(agentName)}</span>
                    <span className="font-mono text-[10px] font-medium">{agentName}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
