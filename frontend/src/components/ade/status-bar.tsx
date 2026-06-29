'use client';

import React from 'react';
import { useDeliberationStore } from '../../store/use-deliberation-store';
import { Layers } from 'lucide-react';

export default function StatusBar() {
  const store = useDeliberationStore();

  const getActiveStageLabel = () => {
    const active = store.stagesConfig.find(s => s.name === store.activeStage);
    return active ? active.label : 'Inactive';
  };

  return (
    <div className="h-10 border-t border-[#2d2d5e]/50 bg-[#080816] flex items-center justify-between px-4 text-xs text-gray-400 select-none z-10">
      {/* Active Pipeline Status */}
      <div className="flex items-center gap-2 overflow-hidden">
        <Layers className="h-4 w-4 text-[#6c5ce7] flex-shrink-0 animate-pulse" />
        <span className="font-semibold text-gray-300 whitespace-nowrap">Pipeline Active:</span>
        <span className="text-[#00cec9] font-medium truncate max-w-[150px] sm:max-w-[300px]">{getActiveStageLabel()}</span>
      </div>

      {/* Progress Bar Center */}
      <div className="flex-1 max-w-md mx-8 hidden md:flex items-center gap-3">
        <div className="flex-1 bg-[#14142b] border border-[#2d2d5e]/50 rounded-full h-2.5 overflow-hidden">
          <div 
            className="bg-gradient-to-r from-[#6c5ce7] to-[#00cec9] h-full transition-all duration-500 rounded-full relative"
            style={{ width: `${store.progressPercent}%` }}
          >
            {/* Glowing tip indicator */}
            <div className="absolute right-0 top-0 bottom-0 w-1 bg-white shadow-[0_0_8px_#ffffff]" />
          </div>
        </div>
        <span className="font-mono font-semibold text-white text-[11px] whitespace-nowrap">
          {store.progressPercent}%
        </span>
      </div>

      {/* Status Stats */}
      <div className="flex items-center gap-4 text-[11px]">
        <div className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-[#00cec9]" />
          <span className="hidden sm:inline">Active Session:</span>
          <span className="font-mono text-gray-300">{store.activeProject.substring(0,6)}...</span>
        </div>
        <div className="border-l border-[#2d2d5e]/50 h-4" />
        <span className="font-mono text-gray-300 uppercase">
          Mode: {store.viewMode}
        </span>
      </div>
    </div>
  );
}
