'use client';

import React, { useState, useEffect } from 'react';
import { useDeliberationStore, Idea } from '../../store/use-deliberation-store';
import { useDeliberationSimulation } from '../../hooks/use-deliberation-simulation';
import LeftSidebar from './left-sidebar';
import RightSidebar from './right-sidebar';
import PipelineNavigator from './pipeline-navigator';
import WorkspaceView from './workspace-view';
import StatusBar from './status-bar';
import ReplayOverlay from './replay-overlay';
import IdeaDetailModal from './shared/idea-detail-modal';

// Visualizations
import ConfidenceTimeline from './visualizations/confidence-timeline';
import DeliberationGraph from './visualizations/deliberation-graph';
import TreeOfThought from './visualizations/tree-of-thought';
import MindmapView from './visualizations/mindmap-view';

import { 
  Network, 
  TrendingUp, 
  Compass, 
  GitBranch, 
  Layers,
  ArrowLeftRight,
  Bot
} from 'lucide-react';
import { Button } from '../ui/button';

export default function StudioView() {
  const store = useDeliberationStore();
  const simulation = useDeliberationSimulation(); // starts checking loop active dependencies
  const [selectedIdea, setSelectedIdea] = useState<Idea | null>(null);
  const [activeTab, setActiveTab] = useState<'stage' | 'graph' | 'timeline' | 'tree' | 'mindmap'>('stage');

  // Spacebar trigger play/pause hotkey
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code === 'Space') {
        // Prevent default space action (scrolling) if not in textarea
        if (document.activeElement?.tagName !== 'TEXTAREA' && document.activeElement?.tagName !== 'INPUT') {
          e.preventDefault();
          if (store.status !== 'completed') {
            store.setIsPlaying(!store.isPlaying);
          }
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [store.isPlaying, store.status]);

  return (
    <div className="flex-1 flex flex-col h-screen overflow-hidden bg-[#050510] text-[#f8f8fa]">
      
      {/* Upper Navigation Header Bar */}
      <header className="h-14 border-b border-[#2d2d5e]/50 bg-[#0d0d24] flex items-center justify-between px-4 z-20 flex-shrink-0 select-none">
        {/* Left Side: Brand */}
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-[#6c5ce7] to-[#00cec9] flex items-center justify-center shadow-[0_0_8px_rgba(108,92,231,0.4)]">
            <Bot className="h-4.5 w-4.5 text-white animate-pulse" />
          </div>
          <span className="font-extrabold tracking-wider text-white text-sm">
            ADE STUDIO
          </span>
        </div>

        {/* Center: Interactive Tabs Visualizations selector */}
        <div className="flex items-center bg-[#050510] p-1 rounded-lg border border-[#2d2d5e]/50 max-w-lg">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setActiveTab('stage')}
            className={`text-[10px] h-7 px-3 flex items-center gap-1 ${activeTab === 'stage' ? 'bg-[#6c5ce7]/20 text-white border border-[#6c5ce7]/30' : 'text-gray-400'}`}
          >
            <Layers className="h-3.5 w-3.5" /> Pipeline stages
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setActiveTab('graph')}
            className={`text-[10px] h-7 px-3 flex items-center gap-1 ${activeTab === 'graph' ? 'bg-[#6c5ce7]/20 text-white border border-[#6c5ce7]/30' : 'text-gray-400'}`}
          >
            <Network className="h-3.5 w-3.5" /> Workflow Graph
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setActiveTab('timeline')}
            className={`text-[10px] h-7 px-3 flex items-center gap-1 ${activeTab === 'timeline' ? 'bg-[#6c5ce7]/20 text-white border border-[#6c5ce7]/30' : 'text-gray-400'}`}
          >
            <TrendingUp className="h-3.5 w-3.5" /> Confidence Timeline
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setActiveTab('tree')}
            className={`text-[10px] h-7 px-3 flex items-center gap-1 ${activeTab === 'tree' ? 'bg-[#6c5ce7]/20 text-white border border-[#6c5ce7]/30' : 'text-gray-400'}`}
          >
            <Compass className="h-3.5 w-3.5" /> Tree of Thought
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setActiveTab('mindmap')}
            className={`text-[10px] h-7 px-3 flex items-center gap-1 ${activeTab === 'mindmap' ? 'bg-[#6c5ce7]/20 text-white border border-[#6c5ce7]/30' : 'text-gray-400'}`}
          >
            <GitBranch className="h-3.5 w-3.5" /> Mindmap
          </Button>
        </div>

        {/* Right Side: Toggle modes */}
        <Button
          onClick={() => store.setViewMode('executive')}
          className="text-xs bg-[#2d2d5e]/30 hover:bg-[#6c5ce7]/20 border border-[#2d2d5e]/60 text-gray-300 hover:text-white flex items-center gap-1.5 h-8 py-1.5 px-3 rounded-lg"
        >
          <ArrowLeftRight className="h-3.5 w-3.5" /> Executive Mode
        </Button>
      </header>

      {/* Main Panel Content Split */}
      <div className="flex-1 flex min-h-0 relative">
        <LeftSidebar />

        {/* Workspace core wrapper */}
        <div className="flex-1 flex flex-col min-w-0 bg-[#050510] cyber-grid relative">
          
          {/* Timeline stage bar selector (only when viewing pipeline stage view) */}
          {activeTab === 'stage' && <PipelineNavigator />}

          {/* Workspace view content dispatcher */}
          <div className="flex-1 overflow-y-auto p-4 custom-scrollbar min-h-0">
            {activeTab === 'stage' && (
              <WorkspaceView onSelectIdea={(idea) => setSelectedIdea(idea)} />
            )}
            {activeTab === 'graph' && <DeliberationGraph />}
            {activeTab === 'timeline' && <ConfidenceTimeline />}
            {activeTab === 'tree' && <TreeOfThought />}
            {activeTab === 'mindmap' && <MindmapView />}
          </div>

          {/* Bottom simulation controller bar overlay */}
          <ReplayOverlay />
        </div>

        <RightSidebar />
      </div>

      {/* Bottom Status bar info */}
      <StatusBar />

      {/* Idea detail modal popup details inspector */}
      {selectedIdea && (
        <IdeaDetailModal idea={selectedIdea} onClose={() => setSelectedIdea(null)} />
      )}
    </div>
  );
}
