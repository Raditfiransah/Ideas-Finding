'use client';

import React, { useState, useMemo } from 'react';
import { useDeliberationStore, Idea } from '../../../store/use-deliberation-store';
import { 
  Search, 
  Filter, 
  ArrowUpDown, 
  Lightbulb, 
  Bot, 
  BookOpen, 
  Hourglass,
  SlidersHorizontal,
  ChevronDown
} from 'lucide-react';
import { Button } from '../../ui/button';

interface KnowledgePoolProps {
  onSelectIdea: (idea: Idea) => void;
}

export default function KnowledgePool({ onSelectIdea }: KnowledgePoolProps) {
  const { ideas } = useDeliberationStore();
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedAgentFilter, setSelectedAgentFilter] = useState<string>('all');
  const [selectedCategoryFilter, setSelectedCategoryFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'confidence' | 'title' | 'agent'>('confidence');

  // Compute unique agents and categories for filters
  const uniqueAgents = useMemo(() => {
    const set = new Set(ideas.map(i => i.agent_type));
    return ['all', ...Array.from(set)];
  }, [ideas]);

  const uniqueCategories = useMemo(() => {
    const set = new Set(ideas.map(i => i.category).filter(Boolean));
    return ['all', ...Array.from(set)];
  }, [ideas]);

  // Process sorting and filtering
  const filteredAndSortedIdeas = useMemo(() => {
    let result = [...ideas];

    // 1. Text Search Filter
    if (searchTerm.trim()) {
      const q = searchTerm.toLowerCase();
      result = result.filter(
        i => i.title.toLowerCase().includes(q) || 
             i.summary.toLowerCase().includes(q) || 
             i.category.toLowerCase().includes(q)
      );
    }

    // 2. Agent Filter
    if (selectedAgentFilter !== 'all') {
      result = result.filter(i => i.agent_type === selectedAgentFilter);
    }

    // 3. Category Filter
    if (selectedCategoryFilter !== 'all') {
      result = result.filter(i => i.category === selectedCategoryFilter);
    }

    // 4. Sort
    result.sort((a, b) => {
      if (sortBy === 'confidence') {
        return b.confidence - a.confidence; // desc
      }
      if (sortBy === 'title') {
        return a.title.localeCompare(b.title); // asc
      }
      if (sortBy === 'agent') {
        return a.agent_type.localeCompare(b.agent_type); // asc
      }
      return 0;
    });

    return result;
  }, [ideas, searchTerm, selectedAgentFilter, selectedCategoryFilter, sortBy]);

  // Average confidence
  const avgConfidence = useMemo(() => {
    if (ideas.length === 0) return 0;
    const sum = ideas.reduce((acc, curr) => acc + curr.confidence, 0);
    return Math.round((sum / ideas.length) * 100);
  }, [ideas]);

  if (ideas.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Awaiting idea generation to compile Knowledge Pool...</p>
      </div>
    );
  }

  return (
    <div className="space-y-4 h-full p-4 flex flex-col min-h-0 text-left">
      {/* Knowledge Toolbar controls */}
      <div className="glass-panel rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-md flex-shrink-0">
        {/* Search */}
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search ideas, categories, or keywords..."
            className="w-full bg-[#050510] border border-[#2d2d5e]/50 rounded-lg py-2 pl-9 pr-4 text-xs text-white focus:outline-none focus:border-[#6c5ce7] font-mono"
          />
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Agent Filter */}
          <div className="flex items-center gap-1.5 text-xs text-gray-400">
            <Filter className="h-3.5 w-3.5" />
            <select
              value={selectedAgentFilter}
              onChange={(e) => setSelectedAgentFilter(e.target.value)}
              className="bg-[#050510] border border-[#2d2d5e]/50 rounded-lg p-1.5 text-xs text-gray-300 focus:outline-none focus:border-[#6c5ce7] font-mono"
            >
              <option value="all">All Agents</option>
              {uniqueAgents.filter(a => a !== 'all').map(agent => (
                <option key={agent} value={agent}>{agent}</option>
              ))}
            </select>
          </div>

          {/* Category Filter */}
          <div className="flex items-center gap-1.5 text-xs text-gray-400">
            <SlidersHorizontal className="h-3.5 w-3.5" />
            <select
              value={selectedCategoryFilter}
              onChange={(e) => setSelectedCategoryFilter(e.target.value)}
              className="bg-[#050510] border border-[#2d2d5e]/50 rounded-lg p-1.5 text-xs text-gray-300 focus:outline-none focus:border-[#6c5ce7] font-mono"
            >
              <option value="all">All Categories</option>
              {uniqueCategories.filter(c => c !== 'all').map(cat => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>

          {/* Sort */}
          <div className="flex items-center gap-1.5 text-xs text-gray-400">
            <ArrowUpDown className="h-3.5 w-3.5" />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="bg-[#050510] border border-[#2d2d5e]/50 rounded-lg p-1.5 text-xs text-gray-300 focus:outline-none focus:border-[#6c5ce7] font-mono"
            >
              <option value="confidence">Sort by Confidence</option>
              <option value="title">Sort by Title</option>
              <option value="agent">Sort by Agent</option>
            </select>
          </div>
        </div>
      </div>

      {/* Aggregate metrics */}
      <div className="flex justify-between items-center text-xs text-gray-400 px-1 flex-shrink-0">
        <span>Showing <strong className="text-white">{filteredAndSortedIdeas.length}</strong> of {ideas.length} ideas</span>
        <span>Average Pool Confidence: <strong className="text-[#00cec9]">{avgConfidence}%</strong></span>
      </div>

      {/* Canvas Grid */}
      <div className="flex-1 overflow-y-auto pr-1 custom-scrollbar min-h-0">
        {filteredAndSortedIdeas.length === 0 ? (
          <div className="h-48 border border-dashed border-[#2d2d5e]/50 rounded-xl flex flex-col items-center justify-center text-center p-8 text-gray-500 gap-1.5">
            <Lightbulb className="h-6 w-6 text-gray-700 animate-pulse" />
            <span className="font-semibold text-gray-400">No matching ideas found</span>
            <span className="text-xs text-gray-600 font-mono">Try adjusting your filters or search keywords.</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
            {filteredAndSortedIdeas.map((idea) => (
              <div
                key={idea.idea_id}
                onClick={() => onSelectIdea(idea)}
                className="glass-panel rounded-xl p-4 flex flex-col justify-between cursor-pointer border hover:border-[#6c5ce7]/50 hover:shadow-[0_0_15px_rgba(108,92,231,0.2)] hover:-translate-y-0.5 group transition-all duration-300 relative overflow-hidden"
              >
                {/* Visual glow backdrop for high confidence */}
                {idea.confidence >= 0.92 && (
                  <div className="absolute -right-10 -top-10 h-20 w-20 bg-gradient-to-br from-[#00cec9]/10 to-transparent blur-xl pointer-events-none" />
                )}

                <div>
                  {/* Category & Badge */}
                  <div className="flex justify-between items-center mb-3">
                    <span className="text-[9px] font-mono font-semibold bg-[#2d2d5e]/50 text-gray-300 border border-[#2d2d5e]/80 px-2 py-0.5 rounded uppercase">
                      {idea.category || 'General'}
                    </span>
                    <span className="text-[10px] font-bold font-mono text-[#00cec9]">
                      {Math.round(idea.confidence * 100)}%
                    </span>
                  </div>

                  {/* Title */}
                  <h4 className="text-xs font-bold text-white group-hover:text-[#6c5ce7] transition-all line-clamp-1 mb-2">
                    {idea.title}
                  </h4>

                  {/* Summary */}
                  <p className="text-xs text-gray-400 font-mono leading-relaxed line-clamp-3 mb-4">
                    {idea.summary}
                  </p>
                </div>

                {/* Footer specs */}
                <div className="flex items-center justify-between pt-2.5 border-t border-[#2d2d5e]/20 text-[9px] text-gray-500 font-mono">
                  <span className="flex items-center gap-1">
                    <Bot className="h-3 w-3 text-[#6c5ce7]" /> {idea.agent_type}
                  </span>
                  <span className="flex items-center gap-1">
                    <BookOpen className="h-3 w-3 text-gray-600" /> {idea.evidence.length} refs
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
