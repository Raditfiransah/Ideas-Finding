'use client';

import React, { useState } from 'react';
import { useDeliberationStore } from '../../store/use-deliberation-store';
import { 
  FolderGit2, 
  History, 
  Bot, 
  Settings2, 
  ChevronLeft, 
  ChevronRight, 
  Layers,
  Sparkles,
  ShieldCheck,
  ArrowRightCircle
} from 'lucide-react';
import { Button } from '../ui/button';

export default function LeftSidebar() {
  const store = useDeliberationStore();
  const [collapsed, setCollapsed] = useState(false);
  const [activeTab, setActiveTab] = useState<'projects' | 'history' | 'agents' | 'settings'>('projects');

  if (collapsed) {
    return (
      <div className="w-16 h-full flex flex-col items-center bg-[#0d0d24] border-r border-[#2d2d5e]/50 py-4 transition-all duration-300">
        <Button 
          variant="ghost" 
          size="icon" 
          onClick={() => setCollapsed(false)}
          className="mb-8 hover:bg-[#6c5ce7]/20 hover:text-white"
        >
          <ChevronRight className="h-5 w-5" />
        </Button>
        <div className="flex flex-col gap-6">
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={() => { setCollapsed(false); setActiveTab('projects'); }}
            className={`hover:bg-[#6c5ce7]/20 ${activeTab === 'projects' ? 'text-[#6c5ce7]' : ''}`}
            title="Projects"
          >
            <FolderGit2 className="h-5 w-5" />
          </Button>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={() => { setCollapsed(false); setActiveTab('history'); }}
            className={`hover:bg-[#6c5ce7]/20 ${activeTab === 'history' ? 'text-[#6c5ce7]' : ''}`}
            title="History"
          >
            <History className="h-5 w-5" />
          </Button>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={() => { setCollapsed(false); setActiveTab('agents'); }}
            className={`hover:bg-[#6c5ce7]/20 ${activeTab === 'agents' ? 'text-[#6c5ce7]' : ''}`}
            title="Agent Library"
          >
            <Bot className="h-5 w-5" />
          </Button>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={() => { setCollapsed(false); setActiveTab('settings'); }}
            className={`hover:bg-[#6c5ce7]/20 ${activeTab === 'settings' ? 'text-[#6c5ce7]' : ''}`}
            title="Settings"
          >
            <Settings2 className="h-5 w-5" />
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="w-80 h-full flex flex-col bg-[#0d0d24] border-r border-[#2d2d5e]/50 transition-all duration-300 relative">
      {/* Sidebar Header */}
      <div className="p-4 border-b border-[#2d2d5e]/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Layers className="h-6 w-6 text-[#6c5ce7]" />
          <span className="font-bold tracking-wider bg-gradient-to-r from-[#6c5ce7] to-[#00cec9] bg-clip-text text-transparent">
            ADE CONTROL
          </span>
        </div>
        <Button 
          variant="ghost" 
          size="icon" 
          onClick={() => setCollapsed(true)}
          className="hover:bg-[#6c5ce7]/20 hover:text-white"
        >
          <ChevronLeft className="h-4 w-4" />
        </Button>
      </div>

      {/* Tabs Selector */}
      <div className="grid grid-cols-4 p-2 gap-1 border-b border-[#2d2d5e]/50">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setActiveTab('projects')}
          className={`text-xs px-1 ${activeTab === 'projects' ? 'bg-[#6c5ce7]/20 text-white border-b-2 border-[#6c5ce7]' : 'text-gray-400'}`}
        >
          Projects
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setActiveTab('history')}
          className={`text-xs px-1 ${activeTab === 'history' ? 'bg-[#6c5ce7]/20 text-white border-b-2 border-[#6c5ce7]' : 'text-gray-400'}`}
        >
          History
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setActiveTab('agents')}
          className={`text-xs px-1 ${activeTab === 'agents' ? 'bg-[#6c5ce7]/20 text-white border-b-2 border-[#6c5ce7]' : 'text-gray-400'}`}
        >
          Agents
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setActiveTab('settings')}
          className={`text-xs px-1 ${activeTab === 'settings' ? 'bg-[#6c5ce7]/20 text-white border-b-2 border-[#6c5ce7]' : 'text-gray-400'}`}
        >
          Config
        </Button>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
        {activeTab === 'projects' && (
          <div className="space-y-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Active Project</h3>
            <div className="space-y-2">
              {store.projects.map((project) => (
                <div
                  key={project}
                  onClick={() => store.setActiveProject(project)}
                  className={`p-3 rounded-lg border cursor-pointer flex items-center justify-between transition-all ${
                    store.activeProject === project
                      ? 'border-[#6c5ce7] bg-[#6c5ce7]/10 text-white'
                      : 'border-[#2d2d5e]/50 hover:border-gray-500 text-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-2 overflow-hidden">
                    <FolderGit2 className={`h-4 w-4 flex-shrink-0 ${store.activeProject === project ? 'text-[#6c5ce7]' : 'text-gray-400'}`} />
                    <span className="text-sm font-medium truncate">{project}</span>
                  </div>
                  {store.activeProject === project && <div className="h-2 w-2 rounded-full bg-[#00cec9]" />}
                </div>
              ))}
            </div>
            <div className="pt-4 border-t border-[#2d2d5e]/30">
              <Button className="w-full bg-gradient-to-r from-[#6c5ce7] to-[#8072f5] hover:opacity-90 text-white text-xs py-2">
                Create New Project
              </Button>
            </div>
          </div>
        )}

        {activeTab === 'history' && (
          <div className="space-y-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Deliberation History</h3>
            <div className="space-y-2">
              {store.historySessions.map((session) => (
                <div
                  key={session.id}
                  className="p-3 rounded-lg border border-[#2d2d5e]/50 bg-[#14142b]/40 hover:bg-[#14142b]/80 transition-all group"
                >
                  <div className="flex justify-between items-start mb-1">
                    <h4 className="text-sm font-medium text-gray-200 group-hover:text-white line-clamp-2">{session.title}</h4>
                    <span className="text-[10px] text-gray-500 whitespace-nowrap">{session.date}</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-gray-400 mt-2">
                    <span className="flex items-center gap-1">
                      <Bot className="h-3 w-3" /> {session.agentsCount} agents
                    </span>
                    <span className="text-[#00cec9] font-medium">{session.confidence}% confidence</span>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2">
                    <Button 
                      variant="ghost" 
                      onClick={() => store.loadHistorySession(session.id)}
                      className="text-[11px] h-7 bg-[#2d2d5e]/20 hover:bg-[#6c5ce7]/20 border border-[#2d2d5e]/30 text-gray-300 hover:text-white"
                    >
                      Load Session
                    </Button>
                    <Button 
                      variant="ghost" 
                      onClick={() => {
                        store.loadHistorySession(session.id);
                        store.setViewMode('studio');
                      }}
                      className="text-[11px] h-7 bg-[#00cec9]/10 hover:bg-[#00cec9]/20 border border-[#00cec9]/20 text-[#00cec9] hover:text-white flex items-center justify-center gap-1"
                    >
                      Inspect <ArrowRightCircle className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'agents' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Deliberation Council</h3>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#6c5ce7]/20 text-[#6c5ce7] font-semibold">
                {store.agents.filter(a => a.enabled).length} Enabled
              </span>
            </div>
            <div className="space-y-2">
              {store.agents.map((agent) => (
                <div
                  key={agent.agent_id}
                  className="flex items-center justify-between p-2 rounded-lg border border-[#2d2d5e]/30 bg-[#14142b]/20 hover:bg-[#14142b]/50 transition-all"
                >
                  <div className="flex items-center gap-3">
                    <div className="h-8 w-8 rounded-full bg-[#1e1e3f] border border-[#2d2d5e]/80 flex items-center justify-center text-lg">
                      {agent.avatar}
                    </div>
                    <div>
                      <h4 className="text-xs font-semibold text-gray-200">{agent.name}</h4>
                      <p className="text-[9px] text-gray-400 line-clamp-1">{agent.thinking_style}</p>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={agent.enabled}
                    onChange={() => {
                      store.setAgents((prev) =>
                        prev.map((a) =>
                          a.agent_id === agent.agent_id ? { ...a, enabled: !a.enabled } : a
                        )
                      );
                    }}
                    className="accent-[#6c5ce7] cursor-pointer h-4 w-4 rounded"
                    disabled={agent.agent_id === 'moderator' || agent.agent_id === 'judge'}
                  />
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'settings' && (
          <div className="space-y-4 text-gray-300">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Engine Parameters</h3>
            
            <div className="space-y-3">
              <div>
                <label className="text-xs text-gray-400 block mb-1">Deliberation Speed</label>
                <div className="grid grid-cols-3 gap-1 bg-[#14142b] p-1 rounded-lg border border-[#2d2d5e]/50">
                  {[1, 2, 5].map((speed) => (
                    <Button
                      key={speed}
                      variant="ghost"
                      size="sm"
                      onClick={() => store.setSpeed(speed)}
                      className={`text-xs h-7 ${store.speed === speed ? 'bg-[#6c5ce7] text-white' : 'text-gray-400'}`}
                    >
                      {speed}x
                    </Button>
                  ))}
                </div>
              </div>

              <div>
                <label className="text-xs text-gray-400 block mb-1">Max Iterations</label>
                <select className="w-full bg-[#14142b] border border-[#2d2d5e]/50 rounded-lg p-2 text-xs focus:outline-none focus:border-[#6c5ce7]">
                  <option>3 Rounds (Recommended)</option>
                  <option>5 Rounds (Detailed)</option>
                  <option>1 Round (Fast)</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-gray-400 block mb-1 flex items-center justify-between">
                  <span>Temperature Bias</span>
                  <span className="text-[10px] text-[#6c5ce7]">0.7 (Creative)</span>
                </label>
                <input 
                  type="range" 
                  min="0" 
                  max="100" 
                  defaultValue="70"
                  className="w-full accent-[#6c5ce7]" 
                />
              </div>

              <div className="pt-2">
                <div className="flex items-start gap-2 bg-[#00cec9]/5 border border-[#00cec9]/20 rounded-lg p-3 text-[11px] text-[#00cec9]">
                  <ShieldCheck className="h-4 w-4 flex-shrink-0 mt-0.5" />
                  <p>Web Search RAG will automatically trigger to gather citations when confidence drops below 85%.</p>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Sidebar Footer */}
      <div className="p-4 border-t border-[#2d2d5e]/50 flex flex-col gap-2 bg-[#080816]">
        <div className="flex items-center justify-between text-xs text-gray-400">
          <span>Active Session</span>
          <span className="font-semibold text-white">#ade-{(store.activeProject || 'rec').substring(0,3).toLowerCase()}</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-[#00cec9] animate-pulse" />
          <span className="text-[10px] text-[#00cec9] font-semibold tracking-wider uppercase">
            WebSocket Node Ready
          </span>
        </div>
      </div>
    </div>
  );
}
