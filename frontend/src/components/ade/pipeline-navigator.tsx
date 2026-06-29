'use client';

import React from 'react';
import { useDeliberationStore, StageName } from '../../store/use-deliberation-store';
import { Check, ArrowRight } from 'lucide-react';

export default function PipelineNavigator() {
  const store = useDeliberationStore();

  const getStageIndex = (name: StageName) => {
    return store.stagesConfig.findIndex(s => s.name === name);
  };

  const activeIndex = getStageIndex(store.activeStage);

  const getStageStatus = (name: StageName) => {
    const idx = getStageIndex(name);
    if (store.status === 'idle') return 'pending';
    if (store.status === 'completed') return 'completed';
    
    // Custom mapping of active simulator statuses to stage configs
    let currentSimIndex = 0;
    if (store.status === 'understanding') currentSimIndex = 0;
    else if (store.status === 'planning') currentSimIndex = 1;
    else if (store.status === 'ideas') currentSimIndex = 2;
    else if (store.status === 'clustering') currentSimIndex = 3;
    else if (store.status === 'fusion') currentSimIndex = 4;
    else if (store.status === 'discussion') currentSimIndex = 5;
    else if (store.status === 'judge') currentSimIndex = 6;

    if (idx < currentSimIndex) return 'completed';
    if (idx === currentSimIndex) return 'active';
    return 'pending';
  };

  return (
    <div className="w-full bg-[#0d0d24]/80 border-b border-[#2d2d5e]/50 py-3 px-4 overflow-x-auto select-none custom-scrollbar">
      <div className="flex items-center justify-between min-w-[900px] max-w-7xl mx-auto">
        {store.stagesConfig.map((stage, idx) => {
          const status = getStageStatus(stage.name);
          const isSelected = store.activeStage === stage.name;

          return (
            <React.Fragment key={stage.name}>
              {/* Stage Node */}
              <div 
                onClick={() => {
                  // Allow clicking completed stages or the active stage to inspect
                  if (status === 'completed' || status === 'active' || store.status === 'completed') {
                    store.setActiveStage(stage.name);
                  }
                }}
                className={`flex flex-col items-center gap-1.5 cursor-pointer group transition-all relative ${
                  status === 'pending' ? 'pointer-events-none opacity-40' : ''
                }`}
              >
                {/* Visual Circle Node */}
                <div className={`h-8 w-8 rounded-full flex items-center justify-center border text-xs font-bold font-mono transition-all duration-300 ${
                  isSelected 
                    ? 'bg-[#6c5ce7] border-[#6c5ce7] text-white shadow-[0_0_12px_rgba(108,92,231,0.6)] scale-110'
                    : status === 'completed'
                    ? 'bg-[#00b894]/20 border-[#00b894] text-[#00b894] group-hover:bg-[#00b894]/30'
                    : status === 'active'
                    ? 'bg-[#1e1e3f] border-[#00cec9] text-[#00cec9] animate-pulse shadow-[0_0_8px_rgba(0,206,201,0.4)]'
                    : 'bg-[#14142b] border-[#2d2d5e] text-gray-500'
                }`}>
                  {status === 'completed' ? (
                    <Check className="h-4 w-4 stroke-[3px]" />
                  ) : (
                    <span>{idx + 1}</span>
                  )}
                </div>

                {/* Text Label */}
                <span className={`text-[10px] font-semibold tracking-wider text-center uppercase transition-all duration-300 ${
                  isSelected
                    ? 'text-white font-bold'
                    : status === 'completed'
                    ? 'text-gray-300 group-hover:text-white'
                    : status === 'active'
                    ? 'text-[#00cec9]'
                    : 'text-gray-600'
                }`}>
                  {stage.label.split(' ')[0]}
                </span>
                
                {/* Subtitle Indicator */}
                <span className={`text-[8px] tracking-wide uppercase leading-none font-mono ${
                  status === 'completed' ? 'text-[#00b894]' :
                  status === 'active' || isSelected ? 'text-[#00cec9]' : 'text-gray-600'
                }`}>
                  {status === 'completed' ? 'Done' :
                   status === 'active' ? 'Active' : 
                   isSelected ? 'Viewing' : 'Waiting'}
                </span>
              </div>

              {/* Connecting Line Arrow */}
              {idx < store.stagesConfig.length - 1 && (
                <div className="flex-1 px-2 max-w-[80px] flex items-center justify-center">
                  <ArrowRight className={`h-4 w-4 ${
                    idx < activeIndex
                      ? 'text-[#00b894] glow-line'
                      : idx === activeIndex
                      ? 'text-[#00cec9] animate-pulse'
                      : 'text-gray-800'
                  }`} />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
