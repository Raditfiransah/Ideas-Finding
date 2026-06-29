'use client';

import React from 'react';
import { useDeliberationStore } from '../../store/use-deliberation-store';
import { 
  Play, 
  Pause, 
  RotateCcw, 
  Download, 
  Terminal, 
  Activity, 
  Database,
  Search,
  Hourglass,
  Clock
} from 'lucide-react';
import { Button } from '../ui/button';

export default function RightSidebar() {
  const store = useDeliberationStore();

  const getStatusColor = () => {
    switch (store.status) {
      case 'completed': return 'bg-[#00b894] text-[#00b894]';
      case 'idle': return 'bg-gray-500 text-gray-500';
      case 'paused': return 'bg-yellow-500 text-yellow-500';
      default: return 'bg-[#00cec9] text-[#00cec9]';
    }
  };

  const getStatusText = () => {
    if (store.status === 'idle') return 'Ready';
    if (store.status === 'completed') return 'Completed';
    if (store.status === 'paused') return 'Paused';
    return `Running Stage: ${store.status.toUpperCase()}`;
  };

  const formatTime = (ms: number) => {
    const totalSecs = Math.floor(ms / 1000);
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins}m ${secs.toString().padStart(2, '0')}s`;
  };

  return (
    <div className="w-80 h-full flex flex-col bg-[#0d0d24] border-l border-[#2d2d5e]/50 py-4 overflow-hidden">
      {/* Session State */}
      <div className="px-4 pb-4 border-b border-[#2d2d5e]/50">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Session Status</h3>
        <div className="flex items-center justify-between bg-[#14142b]/50 border border-[#2d2d5e]/50 rounded-lg p-3">
          <div className="flex items-center gap-2">
            <div className={`h-2.5 w-2.5 rounded-full ${getStatusColor().split(' ')[0]} animate-pulse`} />
            <span className="text-xs font-semibold text-white truncate max-w-[150px]">{getStatusText()}</span>
          </div>
          <span className="text-[10px] text-gray-400 font-mono">{formatTime(store.elapsedTimeMs)}</span>
        </div>
      </div>

      {/* Statistics */}
      <div className="px-4 py-4 border-b border-[#2d2d5e]/50 flex-shrink-0">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Live Statistics</h3>
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="bg-[#14142b]/30 border border-[#2d2d5e]/30 rounded-lg p-2.5">
            <span className="text-gray-400 block text-[10px]">Active Agents</span>
            <span className="text-lg font-bold text-white mt-1 block">
              {store.agents.filter(a => a.enabled).length}
            </span>
          </div>
          <div className="bg-[#14142b]/30 border border-[#2d2d5e]/30 rounded-lg p-2.5">
            <span className="text-gray-400 block text-[10px]">Ideas Generated</span>
            <span className="text-lg font-bold text-[#6c5ce7] mt-1 block">
              {store.ideas.length}
            </span>
          </div>
          <div className="bg-[#14142b]/30 border border-[#2d2d5e]/30 rounded-lg p-2.5">
            <span className="text-gray-400 block text-[10px]">Topic Clusters</span>
            <span className="text-lg font-bold text-[#00cec9] mt-1 block">
              {store.clusters.length}
            </span>
          </div>
          <div className="bg-[#14142b]/30 border border-[#2d2d5e]/30 rounded-lg p-2.5">
            <span className="text-gray-400 block text-[10px]">Solutions Fused</span>
            <span className="text-lg font-bold text-pink-500 mt-1 block">
              {store.fusions.length}
            </span>
          </div>
        </div>
      </div>

      {/* Memory Stats */}
      <div className="px-4 py-4 border-b border-[#2d2d5e]/50 flex-shrink-0">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Memory Allocation</h3>
        <div className="space-y-2 text-xs">
          <div className="flex items-center justify-between text-gray-400">
            <span className="flex items-center gap-1.5"><Activity className="h-3.5 w-3.5 text-[#6c5ce7]" /> Session Memory</span>
            <span className="font-mono text-white font-semibold">{store.memoryUsage.session}</span>
          </div>
          <div className="flex items-center justify-between text-gray-400">
            <span className="flex items-center gap-1.5"><Database className="h-3.5 w-3.5 text-[#00cec9]" /> Knowledge Pool</span>
            <span className="font-mono text-white font-semibold">{store.memoryUsage.knowledgePool}</span>
          </div>
          <div className="flex items-center justify-between text-gray-400">
            <span className="flex items-center gap-1.5"><Database className="h-3.5 w-3.5 text-pink-500" /> Vector Database</span>
            <span className="font-mono text-white font-semibold">{store.memoryUsage.vectorIndex}</span>
          </div>
        </div>
      </div>

      {/* Log Ticker Terminal */}
      <div className="flex-1 px-4 py-4 flex flex-col min-h-0">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1.5">
            <Terminal className="h-3.5 w-3.5 text-[#6c5ce7]" /> Live Ticker Logs
          </h3>
          {store.logs.length > 0 && (
            <span className="text-[10px] text-gray-500 font-mono">Count: {store.logs.length}</span>
          )}
        </div>
        <div className="flex-1 bg-[#050510] border border-[#2d2d5e]/50 rounded-lg p-3 overflow-y-auto font-mono text-[10px] space-y-2.5 custom-scrollbar select-none text-left">
          {store.logs.length === 0 ? (
            <div className="text-gray-600 flex flex-col items-center justify-center h-full gap-2 text-center py-6">
              <Hourglass className="h-5 w-5 text-gray-700 animate-spin" />
              <span>Awaiting input execution prompt. Start the simulation.</span>
            </div>
          ) : (
            store.logs.slice(-15).map((log, i) => (
              <div key={i} className="leading-relaxed border-b border-[#2d2d5e]/10 pb-1.5">
                <span className="text-gray-500">[{log.timestamp}]</span>{' '}
                <span className={
                  log.type === 'success' ? 'text-[#00b894] font-semibold' :
                  log.type === 'error' ? 'text-red-500 font-semibold' :
                  log.type === 'warning' ? 'text-yellow-500' :
                  log.type === 'agent' ? 'text-[#00cec9]' : 'text-gray-300'
                }>
                  {log.source}:
                </span>{' '}
                <span className="text-gray-400">{log.message}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Quick Actions Panel */}
      <div className="px-4 pt-4 border-t border-[#2d2d5e]/50 bg-[#080816] flex flex-col gap-2">
        <div className="grid grid-cols-2 gap-2">
          {store.isPlaying ? (
            <Button 
              onClick={() => store.setIsPlaying(false)}
              className="text-xs h-9 bg-yellow-600 hover:bg-yellow-500 text-white flex items-center justify-center gap-1.5"
            >
              <Pause className="h-3.5 w-3.5" /> Pause
            </Button>
          ) : (
            <Button 
              onClick={() => store.setIsPlaying(true)}
              className="text-xs h-9 bg-[#6c5ce7] hover:bg-[#8072f5] text-white flex items-center justify-center gap-1.5"
              disabled={store.status === 'completed'}
            >
              <Play className="h-3.5 w-3.5" /> Resume
            </Button>
          )}
          <Button 
            onClick={() => store.resetSession()}
            variant="ghost"
            className="text-xs h-9 bg-[#2d2d5e]/30 hover:bg-red-950/30 hover:text-red-400 border border-[#2d2d5e]/50 text-gray-300 flex items-center justify-center gap-1.5"
          >
            <RotateCcw className="h-3.5 w-3.5" /> Reset
          </Button>
        </div>
        <Button 
          variant="ghost"
          className="text-xs h-9 bg-[#14142b]/80 hover:bg-[#14142b] border border-[#2d2d5e]/50 text-gray-300 hover:text-white flex items-center justify-center gap-1.5"
          disabled={store.status !== 'completed'}
        >
          <Download className="h-3.5 w-3.5" /> Export Final Report
        </Button>
      </div>
    </div>
  );
}
