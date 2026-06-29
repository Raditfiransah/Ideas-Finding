'use client';

import React, { useMemo } from 'react';
import { useDeliberationStore, Subproblem } from '../../../store/use-deliberation-store';
import { 
  ReactFlow, 
  Background, 
  Controls,
  Edge,
  Node,
  Position
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

export default function MindmapView() {
  const store = useDeliberationStore();

  const nodes: Node[] = useMemo(() => {
    const list: Node[] = [];

    // 1. Core Problem Node (Center)
    list.push({
      id: 'root',
      type: 'default',
      data: { 
        label: (
          <div className="p-2 font-mono text-[10px] text-center select-none text-left">
            <strong className="text-white uppercase text-xs block mb-1">🎯 Core Goal</strong>
            <span className="text-[#6c5ce7] font-semibold line-clamp-2">
              {store.problemUnderstanding?.goal || 'Decompose user requirements'}
            </span>
          </div>
        ) 
      },
      position: { x: 280, y: 160 },
      style: {
        background: 'rgba(108, 92, 231, 0.15)',
        border: '2px solid #6c5ce7',
        borderRadius: '12px',
        width: 200,
        boxShadow: '0 0 15px rgba(108, 92, 231, 0.4)',
        backdropFilter: 'blur(8px)'
      }
    });

    // 2. Subproblems Nodes (Branches)
    const branches = store.subproblems;
    branches.forEach((sub: Subproblem, idx: number) => {
      // Calculate branching coordinates in 4 directions around center (280, 160)
      let x = 0;
      let y = 0;
      if (idx === 0) { x = 40; y = 40; }
      else if (idx === 1) { x = 520; y = 40; }
      else if (idx === 2) { x = 40; y = 280; }
      else { x = 520; y = 280; }

      list.push({
        id: `branch-${sub.id}`,
        type: 'default',
        data: { 
          label: (
            <div className="p-2 font-mono text-[9px] text-center select-none text-left">
              <strong className="text-[#00cec9] uppercase text-[10px] block mb-0.5">{sub.title}</strong>
              <span className="text-gray-400 line-clamp-2 leading-relaxed">{sub.description}</span>
            </div>
          ) 
        },
        position: { x, y },
        style: {
          background: 'rgba(20, 20, 43, 0.7)',
          border: '1px solid rgba(0, 206, 201, 0.4)',
          borderRadius: '10px',
          width: 180,
          backdropFilter: 'blur(6px)'
        }
      });
    });

    return list;
  }, [store.problemUnderstanding, store.subproblems]);

  const edges: Edge[] = useMemo(() => {
    const list: Edge[] = [];
    const branches = store.subproblems;

    branches.forEach((sub: Subproblem) => {
      list.push({
        id: `e-root-branch-${sub.id}`,
        source: 'root',
        target: `branch-${sub.id}`,
        animated: true,
        style: { 
          stroke: '#00cec9',
          strokeWidth: 1.5,
          strokeDasharray: '5, 5'
        }
      });
    });

    return list;
  }, [store.subproblems]);

  return (
    <div className="w-full h-[400px] border border-[#2d2d5e]/30 rounded-xl overflow-hidden bg-[#0a0a1a]/40 relative shadow-inner">
      <div className="absolute top-4 left-4 z-10 font-mono text-[10px] text-gray-500 bg-[#050510]/80 px-3 py-1.5 rounded-lg border border-[#2d2d5e]/30">
        DELIBERATION MINDMAP VIEW · React Flow Active
      </div>

      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        className="cyber-grid"
      >
        <Background color="#2d2d5e" gap={16} size={1} />
        <Controls showInteractive={false} className="opacity-70" />
      </ReactFlow>
    </div>
  );
}
