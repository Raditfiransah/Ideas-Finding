'use client';

import React from 'react';
import { useDeliberationStore } from '../../store/use-deliberation-store';
import { Play, Pause, FastForward, Info, HelpCircle } from 'lucide-react';
import { Button } from '../ui/button';

export default function ReplayOverlay() {
  const store = useDeliberationStore();

  const getStatusLabel = () => {
    switch (store.status) {
      case 'idle': return 'Awaiting Ingress';
      case 'understanding': return 'Stage 1: Parsing Context';
      case 'planning': return 'Stage 2: Decomposing Goals';
      case 'ideas': return 'Stage 3: Agent Idea Gen';
      case 'clustering': return 'Stage 4: Topic Clustering';
      case 'fusion': return 'Stage 5: Synthesis Fusion';
      case 'discussion': return 'Stage 6: Cross Forum Review';
      case 'judge': return 'Stage 7: Judicial Decision';
      case 'completed': return 'Session Complete';
      case 'paused': return 'Simulation Paused';
      default: return 'Running';
    }
  };

  const getPercentageColor = () => {
    if (store.status === 'completed') return 'bg-[#00b894]';
    return 'bg-[#00cec9]';
  };

  return (
    <div className="glass-panel border-t border-[#2d2d5e]/50 bg-[#0d0d24]/90 p-4 shadow-[0_-5px_15px_rgba(5,5,16,0.5)] z-20 select-none flex-shrink-0 text-left">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center gap-4 justify-between">
        
        {/* Playback Indicators */}
        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="flex items-center gap-1.5">
            {store.isPlaying ? (
              <Button 
                onClick={() => store.setIsPlaying(false)}
                size="icon" 
                className="h-8 w-8 rounded-full bg-yellow-600 hover:bg-yellow-500 text-white shadow-md border border-yellow-500/20"
              >
                <Pause className="h-4.5 w-4.5" />
              </Button>
            ) : (
              <Button 
                onClick={() => store.setIsPlaying(true)}
                size="icon" 
                className="h-8 w-8 rounded-full bg-[#6c5ce7] hover:bg-[#8072f5] text-white shadow-md border border-[#6c5ce7]/30"
                disabled={store.status === 'completed'}
              >
                <Play className="h-4.5 w-4.5" />
              </Button>
            )}
            
            {/* Speed Multiplier toggle */}
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                const nextSpeed = store.speed === 1 ? 2 : store.speed === 2 ? 5 : 1;
                store.setSpeed(nextSpeed);
              }}
              className="text-[10px] h-8 bg-[#1e1e3f]/50 border border-[#2d2d5e]/50 hover:bg-[#6c5ce7]/20 text-gray-300 font-mono flex items-center gap-1 hover:text-white"
            >
              <FastForward className="h-3 w-3 text-[#6c5ce7]" /> {store.speed}x
            </Button>
          </div>

          <div className="border-l border-[#2d2d5e]/50 h-6 hidden sm:block" />

          {/* Running Status Label */}
          <div className="flex flex-col">
            <span className="text-[9px] font-mono text-gray-500 uppercase">Playback Ingestion Status</span>
            <span className="text-xs font-semibold text-white font-mono uppercase tracking-wider">{getStatusLabel()}</span>
          </div>
        </div>

        {/* Scrub progress timeline */}
        <div className="flex-1 w-full max-w-xl flex items-center gap-3">
          <div className="flex-1 bg-[#14142b] border border-[#2d2d5e]/60 rounded-full h-2.5 overflow-hidden relative">
            <div 
              className={`h-full ${getPercentageColor()} transition-all duration-300 relative`}
              style={{ width: `${store.progressPercent}%` }}
            >
              <div className="absolute right-0 top-0 bottom-0 w-0.5 bg-white" />
            </div>
          </div>
          <span className="font-mono text-xs text-gray-300 font-semibold">{store.progressPercent}%</span>
        </div>

        {/* Action guidelines instructions */}
        <div className="hidden lg:flex items-center gap-2 text-xs text-gray-400 font-mono">
          <Info className="h-4 w-4 text-[#00cec9] animate-pulse" />
          <span>Press <strong>Space</strong> to Play/Pause at any point.</span>
        </div>

      </div>
    </div>
  );
}
