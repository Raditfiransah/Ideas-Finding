'use client';

import React, { useState } from 'react';
import { useDeliberationStore, Idea } from '../../../store/use-deliberation-store';
import { 
  FolderMinus, 
  FolderPlus, 
  Lightbulb, 
  CheckCircle, 
  AlertTriangle, 
  Compass,
  GitCommit,
  Sparkles,
  Award
} from 'lucide-react';

interface TreeNodeProps {
  label: React.ReactNode;
  children?: React.ReactNode;
  defaultExpanded?: boolean;
}

function TreeNode({ label, children, defaultExpanded = false }: TreeNodeProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);

  return (
    <div className="pl-4 border-l border-[#2d2d5e]/30 select-none my-1">
      <div 
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 cursor-pointer py-1 hover:text-[#6c5ce7] text-gray-300 transition-all font-mono text-xs text-left"
      >
        {children ? (
          expanded ? <FolderMinus className="h-3.5 w-3.5 text-[#6c5ce7]" /> : <FolderPlus className="h-3.5 w-3.5 text-[#00cec9]" />
        ) : (
          <GitCommit className="h-3 w-3 text-gray-600" />
        )}
        <span>{label}</span>
      </div>

      {expanded && children && (
        <div className="pl-1.5 mt-0.5 space-y-1">
          {children}
        </div>
      )}
    </div>
  );
}

export default function TreeOfThought() {
  const { ideas, fusions, finalOutput } = useDeliberationStore();

  return (
    <div className="glass-panel rounded-xl p-5 border border-[#2d2d5e]/30 shadow-md flex flex-col gap-4 text-left">
      <div>
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-1.5 mb-1">
          <Compass className="h-4 w-4 text-[#6c5ce7]" /> Tree of Thought Exploration
        </h3>
        <p className="text-xs text-gray-400 font-mono">
          Explore the hierarchical reasoning pathway mapped dynamically by the deliberation agents.
        </p>
      </div>

      {/* Interactive Tree Box */}
      <div className="bg-[#050510]/50 border border-[#2d2d5e]/50 rounded-lg p-4 overflow-y-auto max-h-[350px] custom-scrollbar">
        {/* Root Node */}
        <TreeNode label={<strong className="text-white">Goal: Parse & Resolve User Request</strong>} defaultExpanded={true}>
          {/* Stage 1: Ideas Generation */}
          <TreeNode label={<span className="text-[#00cec9] font-semibold">1. Branching Hypotheses (Ideas)</span>} defaultExpanded={true}>
            {ideas.map((idea) => (
              <TreeNode 
                key={idea.idea_id} 
                label={<span>💡 {idea.title} ({Math.round(idea.confidence * 100)}% conf)</span>}
              >
                {/* Advantages */}
                <TreeNode label={<span className="text-[#00b894]">Strengths</span>}>
                  {idea.advantages.map((adv, idx) => (
                    <TreeNode key={idx} label={<span className="text-gray-400 flex items-center gap-1"><CheckCircle className="h-3 w-3 text-[#00b894]" /> {adv}</span>} />
                  ))}
                </TreeNode>

                {/* Disadvantages / Risks */}
                {(idea.disadvantages.length > 0 || idea.risks.length > 0) && (
                  <TreeNode label={<span className="text-red-400">Risks / Cons</span>}>
                    {[...idea.disadvantages, ...idea.risks].map((risk, idx) => (
                      <TreeNode key={idx} label={<span className="text-gray-400 flex items-center gap-1"><AlertTriangle className="h-3 w-3 text-red-500" /> {risk}</span>} />
                    ))}
                  </TreeNode>
                )}

                {/* Citations */}
                {idea.references && idea.references.length > 0 && (
                  <TreeNode label={<span className="text-[#6c5ce7]">Citations</span>}>
                    {idea.references.map((ref, idx) => (
                      <TreeNode key={idx} label={<span className="text-gray-500 italic">{ref}</span>} />
                    ))}
                  </TreeNode>
                )}
              </TreeNode>
            ))}
          </TreeNode>

          {/* Stage 2: Idea Fusion */}
          {fusions.length > 0 && (
            <TreeNode label={<span className="text-[#00cec9] font-semibold">2. Synthesis Fusions Candidate</span>} defaultExpanded={true}>
              {fusions.map((fuse) => (
                <TreeNode key={fuse.fusion_id} label={<span>🔗 {fuse.title} ({Math.round(fuse.confidence * 100)}% conf)</span>} defaultExpanded={true}>
                  <TreeNode label={<span className="text-gray-400">Strengths: {fuse.strengths.join(', ')}</span>} />
                  <TreeNode label={<span className="text-gray-400">Risks: {fuse.weaknesses.join(', ')}</span>} />
                </TreeNode>
              ))}
            </TreeNode>
          )}

          {/* Stage 3: Final Judgment */}
          {finalOutput && (
            <TreeNode label={<span className="text-[#00cec9] font-semibold">3. Final Published Consensus</span>} defaultExpanded={true}>
              <TreeNode label={<span className="text-white flex items-center gap-1"><Award className="h-3.5 w-3.5 text-[#00b894] animate-pulse" /> {finalOutput.selected_solution.title}</span>} defaultExpanded={true}>
                <TreeNode label={<span className="text-gray-400">Reason: {finalOutput.reason}</span>} />
                <TreeNode label={<span className="text-gray-400">Trade-offs: {finalOutput.tradeoffs.join(' | ')}</span>} />
              </TreeNode>
            </TreeNode>
          )}
        </TreeNode>
      </div>
    </div>
  );
}
