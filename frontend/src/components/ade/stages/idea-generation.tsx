'use client';

import React, { useState } from 'react';
import { useDeliberationStore, Idea, AgentState } from '../../../store/use-deliberation-store';
import { Bot, Lightbulb, ChevronRight, BarChart2, Shield, Flame } from 'lucide-react';
import { Button } from '../../ui/button';

interface IdeaGenerationProps {
  onSelectIdea: (idea: Idea) => void;
}

export default function IdeaGeneration({ onSelectIdea }: IdeaGenerationProps) {
  const { ideas, agents, status } = useDeliberationStore();
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);

  // Filter agents who actually generate ideas (excluding moderator and judge)
  const generators = agents.filter(
    (a) => a.agent_id !== 'moderator' && a.agent_id !== 'judge' && a.agent_id !== 'consensus'
  );

  const getAgentIdeas = (agentId: string | null) => {
    if (!agentId) return ideas;
    const agent = agents.find((a) => a.agent_id === agentId);
    if (!agent) return [];
    return ideas.filter((i) => i.agent_type.toLowerCase() === agent.name.toLowerCase());
  };

  const selectedAgent = agents.find((a) => a.agent_id === selectedAgentId);
  const activeIdeas = getAgentIdeas(selectedAgentId);

  const getAgentStatusBadge = (agent: AgentState) => {
    switch (agent.status) {
      case 'thinking':
        return (
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-yellow-500/10 border border-yellow-500/30 text-yellow-500 font-semibold uppercase animate-pulse">
            Thinking
          </span>
        );
      case 'done':
        return (
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-[#00b894]/10 border border-[#00b894]/30 text-[#00b894] font-semibold uppercase">
            Done
          </span>
        );
      default:
        return (
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-gray-500/10 border border-gray-500/30 text-gray-500 uppercase">
            Waiting
          </span>
        );
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-full p-4 text-left">
      {/* Left Column: Agents Pipeline List */}
      <div className="lg:col-span-4 flex flex-col gap-3 min-h-0">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
          Generating Council
        </h3>
        <div className="flex-1 overflow-y-auto space-y-2 pr-1 custom-scrollbar">
          {/* "All Agents" Selector */}
          <div
            onClick={() => setSelectedAgentId(null)}
            className={`p-3 rounded-xl border cursor-pointer flex items-center justify-between transition-all ${
              selectedAgentId === null
                ? 'border-[#6c5ce7] bg-[#6c5ce7]/10 text-white'
                : 'border-[#2d2d5e]/30 bg-[#14142b]/20 hover:border-gray-500 text-gray-300'
            }`}
          >
            <div className="flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-[#1e1e3f] flex items-center justify-center text-sm border border-[#2d2d5e]">
                🌍
              </div>
              <div>
                <h4 className="text-xs font-semibold">All Generators</h4>
                <p className="text-[9px] text-gray-400 font-mono mt-0.5">
                  Consolidated pool ({ideas.length} ideas)
                </p>
              </div>
            </div>
            <ChevronRight className="h-4 w-4 text-gray-500" />
          </div>

          {/* Individual Agent Selectors */}
          {generators.map((agent) => {
            const isSelected = selectedAgentId === agent.agent_id;
            const isThinking = agent.status === 'thinking';

            return (
              <div
                key={agent.agent_id}
                onClick={() => setSelectedAgentId(agent.agent_id)}
                className={`p-3 rounded-xl border cursor-pointer flex flex-col gap-2 transition-all ${
                  isThinking ? 'agent-thinking' : ''
                } ${
                  isSelected
                    ? 'border-[#6c5ce7] bg-[#6c5ce7]/10 text-white'
                    : 'border-[#2d2d5e]/30 bg-[#14142b]/20 hover:border-gray-500 text-gray-300'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="h-8 w-8 rounded-full bg-[#1e1e3f] border border-[#2d2d5e] flex items-center justify-center text-base">
                      {agent.avatar}
                    </div>
                    <div>
                      <h4 className="text-xs font-semibold">{agent.name}</h4>
                      <p className="text-[9px] text-gray-400 font-mono">
                        {agent.ideasCount} ideas generated
                      </p>
                    </div>
                  </div>
                  {getAgentStatusBadge(agent)}
                </div>

                {/* Progress bar inside thinking agent */}
                {isThinking && (
                  <div className="w-full bg-[#050510] h-1 rounded-full overflow-hidden">
                    <div 
                      className="bg-[#6c5ce7] h-full transition-all duration-300"
                      style={{ width: `${agent.progress}%` }}
                    />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Right Column: Generated Ideas Grid */}
      <div className="lg:col-span-8 flex flex-col min-h-0">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            {selectedAgent ? `${selectedAgent.name} Ideas` : 'All Generated Ideas'}
          </h3>
          <span className="text-[10px] px-2 py-0.5 font-mono rounded bg-[#2d2d5e]/50 text-gray-400 border border-[#2d2d5e]">
            {activeIdeas.length} Active
          </span>
        </div>

        {activeIdeas.length === 0 ? (
          <div className="flex-1 border border-dashed border-[#2d2d5e]/80 rounded-xl flex flex-col items-center justify-center text-center p-12 text-gray-500 gap-2">
            <Bot className="h-8 w-8 text-gray-700 animate-pulse" />
            <h4 className="text-sm font-semibold text-gray-400">Waiting for generation...</h4>
            <p className="text-xs text-gray-500 max-w-sm font-mono">
              Select a thinking agent on the left sidebar to trace ideas as they get appended into the memory nodes.
            </p>
          </div>
        ) : (
          <div className="flex-1 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-4 pr-1 custom-scrollbar">
            {activeIdeas.map((idea) => (
              <div
                key={idea.idea_id}
                className="glass-panel rounded-xl p-4 flex flex-col justify-between hover:border-[#6c5ce7]/40 hover:shadow-[0_0_12px_rgba(108,92,231,0.15)] group transition-all duration-300"
              >
                <div>
                  {/* Card Header */}
                  <div className="flex justify-between items-start border-b border-[#2d2d5e]/20 pb-2 mb-2.5">
                    <div className="flex items-center gap-1.5 overflow-hidden">
                      <Lightbulb className="h-4 w-4 text-[#6c5ce7] flex-shrink-0" />
                      <span className="text-xs font-bold text-white truncate">{idea.title}</span>
                    </div>
                    <span className="text-[9px] font-mono text-[#00cec9] font-bold bg-[#00cec9]/5 px-2 py-0.5 rounded border border-[#00cec9]/10">
                      {idea.confidence * 100}%
                    </span>
                  </div>

                  {/* Summary */}
                  <p className="text-xs text-gray-300 font-mono leading-relaxed line-clamp-3 mb-3 bg-[#050510]/30 p-2.5 rounded-lg border border-[#2d2d5e]/15">
                    {idea.summary}
                  </p>
                </div>

                {/* Card Footer */}
                <div className="flex items-center justify-between pt-2 border-t border-[#2d2d5e]/20">
                  <div className="flex items-center gap-1 text-[9px] text-gray-400 font-mono">
                    <Bot className="h-3 w-3" />
                    <span>{idea.agent_type}</span>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onSelectIdea(idea)}
                    className="text-[10px] h-6 px-2.5 text-[#6c5ce7] hover:bg-[#6c5ce7]/10 hover:text-white flex items-center justify-center gap-1 font-semibold"
                  >
                    View Details <ChevronRight className="h-3 w-3" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
