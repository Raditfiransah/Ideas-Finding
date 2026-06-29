'use client';

import React, { useMemo } from 'react';
import { useDeliberationStore, StageName } from '../../../store/use-deliberation-store';
import { 
  ReactFlow, 
  Background, 
  Controls,
  Edge,
  Node,
  Position
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

export default function DeliberationGraph() {
  const store = useDeliberationStore();

  const getStageStatus = (name: StageName) => {
    if (store.status === 'completed') return 'completed';
    if (store.status === 'idle') return 'pending';
    
    const stagesOrder: StageName[] = [
      'understanding', 'planning', 'ideas', 'clustering', 
      'fusion', 'discussion', 'judge', 'final_output'
    ];
    const activeIdx = stagesOrder.indexOf(store.activeStage);
    const currentIdx = stagesOrder.indexOf(name);
    
    if (currentIdx < activeIdx) return 'completed';
    if (currentIdx === activeIdx) return 'active';
    return 'pending';
  };

  // Build nodes dynamically depending on active states
  const nodes: Node[] = useMemo(() => {
    return store.stagesConfig.map((stage, idx) => {
      const status = getStageStatus(stage.name);
      const isSelected = store.activeStage === stage.name;
      
      // Calculate hierarchical layout coordinates
      const x = (idx % 4) * 220 + 40;
      const y = Math.floor(idx / 4) * 160 + 60;

      return {
        id: stage.name,
        type: 'default',
        data: { 
          label: (
            <div className="flex flex-col items-center gap-1 text-center p-2 font-mono text-[10px] select-none text-left">
              <div className="flex items-center gap-1.5 font-bold text-white uppercase text-xs mb-1">
                <span>{stage.icon}</span>
                <span>{stage.label.split(' ')[0]}</span>
              </div>
              <span className={`text-[9px] tracking-wider font-semibold uppercase ${
                status === 'completed' ? 'text-[#00b894]' :
                status === 'active' ? 'text-[#00cec9] animate-pulse' : 'text-gray-500'
              }`}>
                {status === 'completed' ? '✓ Completed' :
                 status === 'active' ? '● Active Ingress' : 'Waiting'}
              </span>
            </div>
          ) 
        },
        position: { x, y },
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        style: {
          background: isSelected 
            ? 'rgba(108, 92, 231, 0.15)' 
            : 'rgba(20, 20, 43, 0.65)',
          color: '#ffffff',
          border: isSelected
            ? '2px solid #6c5ce7'
            : status === 'completed'
            ? '1px solid rgba(0, 184, 148, 0.4)'
            : status === 'active'
            ? '1.5px solid #00cec9'
            : '1px solid rgba(45, 45, 94, 0.6)',
          borderRadius: '12px',
          width: 180,
          boxShadow: isSelected
            ? '0 0 15px rgba(108, 92, 231, 0.4)'
            : status === 'active'
            ? '0 0 10px rgba(0, 206, 201, 0.2)'
            : 'none',
          backdropFilter: 'blur(8px)',
          cursor: 'pointer'
        }
      };
    });
  }, [store.stagesConfig, store.activeStage, store.status]);

  // Create connecting edges
  const edges: Edge[] = useMemo(() => {
    const list: Edge[] = [];
    for (let i = 0; i < store.stagesConfig.length - 1; i++) {
      const source = store.stagesConfig[i].name;
      const target = store.stagesConfig[i + 1].name;
      const status = getStageStatus(target);
      
      list.push({
        id: `e-${source}-${target}`,
        source,
        target,
        animated: status === 'active' || status === 'completed',
        style: { 
          stroke: status === 'completed' 
            ? '#00b894' 
            : status === 'active' 
            ? '#00cec9' 
            : 'rgba(45, 45, 94, 0.5)',
          strokeWidth: 2
        }
      });
    }
    return list;
  }, [store.stagesConfig, store.activeStage, store.status]);

  return (
    <div className="w-full h-[400px] border border-[#2d2d5e]/30 rounded-xl overflow-hidden bg-[#0a0a1a]/40 relative shadow-inner">
      <div className="absolute top-4 left-4 z-10 font-mono text-[10px] text-gray-500 bg-[#050510]/80 px-3 py-1.5 rounded-lg border border-[#2d2d5e]/30">
        DELIBERATION PIPELINE GRAPH ENGINE · React Flow Active
      </div>

      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodeClick={(_, node) => {
          store.setActiveStage(node.id as StageName);
        }}
        fitView
        fitViewOptions={{ padding: 0.15 }}
        className="cyber-grid"
      >
        <Background color="#2d2d5e" gap={16} size={1} />
        <Controls showInteractive={false} className="opacity-70" />
      </ReactFlow>
    </div>
  );
}
