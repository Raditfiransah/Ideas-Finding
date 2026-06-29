'use client';

import React, { useState } from 'react';
import { useDeliberationStore, StageName } from '../../store/use-deliberation-store';
import { useDeliberationSimulation } from '../../hooks/use-deliberation-simulation';
import { 
  Sparkles, 
  Search, 
  CheckCircle, 
  Hourglass, 
  Compass, 
  BookOpen, 
  ArrowRight,
  TrendingUp,
  Award
} from 'lucide-react';
import { Button } from '../ui/button';

export default function ExecutiveView() {
  const store = useDeliberationStore();
  const simulation = useDeliberationSimulation();
  const [promptInput, setPromptInput] = useState(store.userPrompt);

  const handleLaunch = () => {
    if (!promptInput.trim()) return;
    store.resetSession();
    store.setUserPrompt(promptInput);
    // Trigger simulation start
    store.setStatus('understanding');
    store.setActiveStage('understanding');
    store.setProgressPercent(5);
    store.setIsPlaying(true);
  };

  const getStageStatusIcon = (stageName: StageName) => {
    if (store.status === 'completed') {
      return <CheckCircle className="h-5 w-5 text-[#00b894]" />;
    }
    if (store.status === 'idle') {
      return <div className="h-5 w-5 rounded-full border border-[#2d2d5e] flex-shrink-0" />;
    }

    const stagesOrder: StageName[] = [
      'understanding', 'planning', 'ideas', 'clustering', 
      'fusion', 'discussion', 'judge', 'final_output'
    ];
    const activeIdx = stagesOrder.indexOf(store.activeStage);
    const currentIdx = stagesOrder.indexOf(stageName);

    if (currentIdx < activeIdx) {
      return <CheckCircle className="h-5 w-5 text-[#00b894] flex-shrink-0" />;
    }
    if (currentIdx === activeIdx) {
      return <Hourglass className="h-5 w-5 text-[#00cec9] animate-spin flex-shrink-0" />;
    }
    return <div className="h-5 w-5 rounded-full border border-[#2d2d5e] flex-shrink-0" />;
  };

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-6 bg-[#050510] cyber-grid overflow-y-auto max-h-[92vh] custom-scrollbar text-center select-none text-left">
      <div className="w-full max-w-2xl space-y-8 py-8">
        
        {/* Title Brand */}
        {store.status === 'idle' && (
          <div className="space-y-3">
            <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-[#6c5ce7] to-[#00cec9] flex items-center justify-center mx-auto shadow-lg shadow-[#6c5ce7]/20">
              <Sparkles className="h-6 w-6 text-white animate-pulse" />
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight sm:text-4xl">
              AI Deliberation Studio
            </h1>
            <p className="text-sm text-gray-400 font-mono max-w-md mx-auto">
              Collaborative multi-agent debate space resolving complex architectural decisions with deep reasoning traces.
            </p>
          </div>
        )}

        {/* Ingress Input prompts */}
        {store.status === 'idle' && (
          <div className="glass-panel border border-[#2d2d5e]/70 rounded-2xl p-4 shadow-xl space-y-4">
            <div className="relative">
              <textarea
                value={promptInput}
                onChange={(e) => setPromptInput(e.target.value)}
                placeholder="Describe your architecture bottleneck, security audit parameters, or feature specifications..."
                className="w-full bg-[#050510]/80 border border-[#2d2d5e]/80 rounded-xl p-4 text-xs text-white min-h-[100px] max-h-[200px] focus:outline-none focus:border-[#6c5ce7] font-mono leading-relaxed placeholder-gray-600"
              />
            </div>
            <div className="flex justify-between items-center text-[10px] text-gray-500 font-mono">
              <span>9 specialized agents will draft, critique, and fuse candidates.</span>
              <Button
                onClick={handleLaunch}
                disabled={!promptInput.trim()}
                className="bg-[#6c5ce7] hover:bg-[#8072f5] text-white text-xs font-semibold py-1.5 px-4 rounded-lg flex items-center gap-1.5 shadow-md"
              >
                Launch Deliberation <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        )}

        {/* Playback checklists */}
        {store.status !== 'idle' && (
          <div className="glass-panel border border-[#2d2d5e]/60 rounded-2xl p-6 shadow-xl space-y-6 text-left max-w-xl mx-auto">
            <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider font-mono">
              Deliberation Execution Pipeline
            </h3>
            
            <div className="space-y-4">
              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('understanding')}
                  <span>Parsing Ingress Context</span>
                </div>
                {store.status === 'understanding' && <span className="text-[#00cec9] animate-pulse">Running</span>}
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('planning')}
                  <span>Decomposing Tasks Parameters</span>
                </div>
                {store.status === 'planning' && <span className="text-[#00cec9] animate-pulse">Running</span>}
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('ideas')}
                  <span>Agent Hypothesis Generation</span>
                </div>
                {store.status === 'ideas' && <span className="text-[#00cec9] animate-pulse">Running ({store.ideas.length} ideas)</span>}
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('discussion')}
                  <span>Cross-Review Debate Forum</span>
                </div>
                {store.status === 'discussion' && <span className="text-[#00cec9] animate-pulse">Running</span>}
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('fusion')}
                  <span>Solution Synthesis & Fusion</span>
                </div>
                {store.status === 'fusion' && <span className="text-[#00cec9] animate-pulse">Running</span>}
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-gray-300">
                <div className="flex items-center gap-3">
                  {getStageStatusIcon('judge')}
                  <span>Judicial Decision Published</span>
                </div>
                {store.status === 'judge' && <span className="text-[#00cec9] animate-pulse">Running</span>}
              </div>
            </div>

            {/* Bottom percentage indicators */}
            <div className="space-y-1.5 pt-2 border-t border-[#2d2d5e]/20">
              <div className="flex justify-between items-center font-mono text-[10px] text-gray-500">
                <span>Progress SLA</span>
                <span>{store.progressPercent}%</span>
              </div>
              <div className="bg-[#050510] h-1.5 rounded-full overflow-hidden border border-[#2d2d5e]/30">
                <div 
                  className="bg-gradient-to-r from-[#6c5ce7] to-[#00cec9] h-full transition-all duration-300"
                  style={{ width: `${store.progressPercent}%` }}
                />
              </div>
            </div>
          </div>
        )}

        {/* Complete Decision card output */}
        {store.status === 'completed' && store.finalOutput && (
          <div className="glass-panel border border-[#00b894]/30 bg-[#00b894]/5 rounded-2xl p-6 shadow-xl space-y-5 text-left max-w-xl mx-auto animate-scale-up">
            
            {/* Title */}
            <div className="flex justify-between items-start border-b border-[#2d2d5e]/30 pb-3">
              <div>
                <span className="text-[9px] font-mono text-gray-500 uppercase block mb-0.5">SELECTED CONSENSUS</span>
                <h3 className="text-base font-bold text-white leading-snug">
                  {store.finalOutput.selected_solution.title}
                </h3>
              </div>
              <div className="text-right">
                <span className="text-[9px] font-mono text-gray-500 block mb-0.5">CONFIDENCE</span>
                <span className="text-sm font-bold text-[#00cec9] font-mono">
                  {Math.round(store.finalOutput.confidence * 100)}%
                </span>
              </div>
            </div>

            {/* Executive Summary */}
            <div className="space-y-1.5">
              <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider font-mono">Executive Summary</span>
              <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/50 p-3 rounded-lg border border-[#2d2d5e]/20">
                {store.finalOutput.executive_summary}
              </p>
            </div>

            {/* Actions: View Studio */}
            <div className="pt-2 flex flex-col sm:flex-row gap-3">
              <Button
                onClick={() => {
                  store.setViewMode('studio');
                  store.setActiveStage('final_output');
                }}
                className="flex-1 bg-[#6c5ce7] hover:bg-[#8072f5] text-white text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-1.5 shadow-md"
              >
                Inspect Reasoning Process <Compass className="h-4 w-4" />
              </Button>
              <Button
                onClick={() => store.resetSession()}
                variant="ghost"
                className="bg-[#2d2d5e]/30 hover:bg-[#2d2d5e]/60 border border-[#2d2d5e]/50 text-gray-300 hover:text-white text-xs py-2 px-4 rounded-lg flex items-center justify-center gap-1.5"
              >
                New Deliberation
              </Button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
