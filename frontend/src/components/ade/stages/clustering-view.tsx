'use client';

import React from 'react';
import { useDeliberationStore, Idea } from '../../../store/use-deliberation-store';
import { FolderHeart, Users, Lightbulb, ChevronRight, Hourglass } from 'lucide-react';
import { Button } from '../../ui/button';

interface ClusteringViewProps {
  onSelectIdea: (idea: Idea) => void;
}

export default function ClusteringView({ onSelectIdea }: ClusteringViewProps) {
  const { clusters, ideas } = useDeliberationStore();

  const getIdeaById = (id: string) => {
    return ideas.find(i => i.idea_id === id);
  };

  if (clusters.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Running Clustering Algorithms on generated ideas pool...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Banner info */}
      <div className="glass-panel border-l-4 border-pink-500 p-5 rounded-r-xl rounded-l-md shadow-lg">
        <div className="flex items-start gap-3">
          <FolderHeart className="h-6 w-6 text-pink-500 flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Semantic Idea Clustering</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              The engine clusters individual agent ideas using semantic embedding models, identifying duplicate ideas, overlapping scopes, and opportunities for compilation.
            </p>
          </div>
        </div>
      </div>

      {/* Clusters List */}
      <div className="space-y-6">
        {clusters.map((cluster) => (
          <div
            key={cluster.cluster_id}
            className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md flex flex-col gap-4"
          >
            {/* Cluster Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#2d2d5e]/30 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-pink-500/10 border border-pink-500/20 text-pink-500">
                    {cluster.cluster_id}
                  </span>
                  <h3 className="text-sm font-bold text-white">{cluster.name}</h3>
                </div>
                <p className="text-xs text-gray-400 font-mono mt-1">{cluster.description}</p>
              </div>

              {/* Cluster stats metrics */}
              <div className="flex items-center gap-4 text-xs font-mono text-gray-400 whitespace-nowrap">
                <span className="flex items-center gap-1.5">
                  <Users className="h-4 w-4 text-[#00cec9]" /> Support: {cluster.total_support}
                </span>
                <span className="h-4 border-l border-[#2d2d5e]" />
                <span className="text-[#00cec9] font-bold">
                  Avg Conf: {Math.round(cluster.average_confidence * 100)}%
                </span>
              </div>
            </div>

            {/* Ideas container grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
              {cluster.idea_ids.map((id) => {
                const idea = getIdeaById(id);
                if (!idea) return null;

                return (
                  <div
                    key={id}
                    onClick={() => onSelectIdea(idea)}
                    className="bg-[#050510]/50 border border-[#2d2d5e]/40 rounded-xl p-4 cursor-pointer hover:border-pink-500/30 hover:shadow-[0_0_10px_rgba(236,72,153,0.1)] transition-all flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex justify-between items-start mb-2">
                        <span className="text-[9px] font-mono bg-[#2d2d5e]/50 text-gray-400 border border-[#2d2d5e]/80 px-1.5 py-0.5 rounded">
                          {idea.agent_type}
                        </span>
                        <span className="text-[10px] font-bold font-mono text-[#00cec9]">
                          {Math.round(idea.confidence * 100)}%
                        </span>
                      </div>
                      <h4 className="text-xs font-bold text-gray-100 line-clamp-1 mb-1">{idea.title}</h4>
                      <p className="text-[11px] text-gray-400 font-mono line-clamp-2 leading-relaxed">{idea.summary}</p>
                    </div>

                    <div className="flex justify-end pt-2 border-t border-[#2d2d5e]/10 mt-3">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-[9px] h-5 px-1 text-pink-500 hover:bg-transparent flex items-center justify-center gap-0.5 font-bold"
                      >
                        Inspect Idea <ChevronRight className="h-3 w-3" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
