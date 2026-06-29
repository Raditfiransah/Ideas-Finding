'use client';

import React from 'react';
import { Idea } from '../../../store/use-deliberation-store';
import { 
  X, 
  Bot, 
  TrendingUp, 
  Award, 
  ShieldAlert, 
  Cpu, 
  BookOpen, 
  CheckCircle,
  HelpCircle
} from 'lucide-react';
import { Button } from '../../ui/button';

interface IdeaDetailModalProps {
  idea: Idea | null;
  onClose: () => void;
}

export default function IdeaDetailModal({ idea, onClose }: IdeaDetailModalProps) {
  if (!idea) return null;

  return (
    <div className="fixed inset-0 bg-[#050510]/80 backdrop-blur-md flex items-center justify-center p-4 z-50 animate-fade-in select-none">
      <div className="glass-panel border border-[#6c5ce7]/30 rounded-2xl w-full max-w-2xl max-h-[85vh] overflow-hidden flex flex-col shadow-2xl animate-scale-up text-left">
        
        {/* Modal Header */}
        <div className="p-4 border-b border-[#2d2d5e]/50 flex justify-between items-start bg-[#0d0d24]">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="h-8 w-8 rounded-full bg-[#1e1e3f] flex items-center justify-center text-lg border border-[#2d2d5e]">
              💡
            </div>
            <div>
              <span className="text-[9px] font-mono text-gray-500 block mb-0.5">HYPOTHESIS DETAIL</span>
              <h3 className="text-sm font-bold text-white pr-6 line-clamp-1">{idea.title}</h3>
            </div>
          </div>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={onClose}
            className="hover:bg-[#6c5ce7]/20 hover:text-white h-7 w-7 rounded-full flex-shrink-0"
          >
            <X className="h-4.5 w-4.5" />
          </Button>
        </div>

        {/* Modal Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5 font-mono text-xs text-gray-300 custom-scrollbar">
          
          {/* Metadata Parameters Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-[#050510]/40 p-3 rounded-lg border border-[#2d2d5e]/30">
            <div>
              <span className="text-[9px] text-gray-500 block uppercase mb-0.5">Author Agent</span>
              <span className="text-[#00cec9] font-semibold flex items-center gap-1">
                <Bot className="h-3.5 w-3.5" /> {idea.agent_type}
              </span>
            </div>
            <div>
              <span className="text-[9px] text-gray-500 block uppercase mb-0.5">Confidence</span>
              <span className="text-white font-semibold flex items-center gap-1">
                <TrendingUp className="h-3.5 w-3.5 text-[#6c5ce7]" /> {Math.round(idea.confidence * 100)}%
              </span>
            </div>
            <div>
              <span className="text-[9px] text-gray-500 block uppercase mb-0.5">Category</span>
              <span className="text-white font-semibold">{idea.category || 'General'}</span>
            </div>
            <div>
              <span className="text-[9px] text-gray-500 block uppercase mb-0.5">Idea ID</span>
              <span className="text-gray-400 font-mono text-[10px]">{idea.idea_id}</span>
            </div>
          </div>

          {/* Summary Section */}
          <div className="space-y-1.5">
            <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider block">Summary</span>
            <p className="bg-[#050510]/20 p-3 rounded-lg border border-[#2d2d5e]/10 leading-relaxed">
              {idea.summary}
            </p>
          </div>

          {/* Reasoning Details */}
          <div className="space-y-1.5">
            <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider block">Reasoning Logic</span>
            <p className="bg-[#050510]/20 p-3 rounded-lg border border-[#2d2d5e]/10 leading-relaxed text-gray-400">
              {idea.reasoning}
            </p>
          </div>

          {/* Pros vs Cons breakdown */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Advantages */}
            <div className="space-y-2">
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <CheckCircle className="h-3.5 w-3.5 text-[#00b894]" /> Advantages
              </span>
              <div className="space-y-1.5">
                {idea.advantages.map((adv, i) => (
                  <div key={i} className="flex items-start gap-1.5 leading-relaxed text-gray-300">
                    <span className="text-[#00b894] font-bold mt-0.5">·</span>
                    <span>{adv}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Disadvantages / Risks */}
            <div className="space-y-2">
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <ShieldAlert className="h-3.5 w-3.5 text-red-500 animate-pulse" /> Risks & Disadvantages
              </span>
              <div className="space-y-1.5">
                {[...idea.disadvantages, ...idea.risks].map((risk, i) => (
                  <div key={i} className="flex items-start gap-1.5 leading-relaxed text-gray-300">
                    <span className="text-red-500 font-bold mt-0.5">·</span>
                    <span>{risk}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Assumptions & required_resources */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-t border-[#2d2d5e]/25 pt-4">
            <div className="space-y-2">
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <HelpCircle className="h-3.5 w-3.5 text-yellow-500" /> Assumptions
              </span>
              <div className="space-y-1.5">
                {idea.assumptions.map((ass, i) => (
                  <div key={i} className="flex items-start gap-1.5 leading-relaxed text-gray-400">
                    <span className="text-yellow-500 font-bold mt-0.5">·</span>
                    <span>{ass}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <Cpu className="h-3.5 w-3.5 text-[#6c5ce7]" /> Required Resources
              </span>
              <div className="space-y-1.5">
                {idea.required_resources.map((res, i) => (
                  <div key={i} className="flex items-start gap-1.5 leading-relaxed text-gray-400">
                    <span className="text-[#6c5ce7] font-bold mt-0.5">·</span>
                    <span>{res}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Citations evidence references */}
          {idea.evidence && idea.evidence.length > 0 && (
            <div className="space-y-2 border-t border-[#2d2d5e]/25 pt-4">
              <span className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1">
                <BookOpen className="h-3.5 w-3.5 text-gray-400" /> Cited Citations & References
              </span>
              <div className="space-y-1.5 bg-[#050510]/10 p-2.5 rounded border border-[#2d2d5e]/15">
                {[...idea.evidence, ...idea.references].map((ref, i) => (
                  <div key={i} className="flex items-start gap-1.5 leading-relaxed text-gray-400 italic">
                    <span className="text-gray-500 font-bold mt-0.5">#</span>
                    <span>{ref}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-[#2d2d5e]/50 flex justify-end bg-[#0d0d24]">
          <Button 
            onClick={onClose}
            className="bg-[#6c5ce7] hover:bg-[#8072f5] text-white text-xs font-semibold py-1.5 px-4 rounded-lg"
          >
            Close Inspector
          </Button>
        </div>

      </div>
    </div>
  );
}
