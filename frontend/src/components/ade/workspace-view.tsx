'use client';

import React from 'react';
import { useDeliberationStore, Idea } from '../../store/use-deliberation-store';
import ProblemUnderstanding from './stages/problem-understanding';
import TaskDecomposition from './stages/task-decomposition';
import IdeaGeneration from './stages/idea-generation';
import KnowledgePool from './stages/knowledge-pool';
import ClusteringView from './stages/clustering-view';
import FusionView from './stages/fusion-view';
import DiscussionView from './stages/discussion-view';
import JudgeView from './stages/judge-view';
import FinalOutputView from './stages/final-output-view';
import { HelpCircle } from 'lucide-react';

interface WorkspaceViewProps {
  onSelectIdea: (idea: Idea) => void;
}

export default function WorkspaceView({ onSelectIdea }: WorkspaceViewProps) {
  const { activeStage, status } = useDeliberationStore();

  // If simulation is idle, show a friendly helper banner
  if (status === 'idle') {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 p-8 gap-2">
        <HelpCircle className="h-8 w-8 text-gray-700 animate-bounce" />
        <h3 className="text-sm font-semibold text-gray-400">Awaiting Ingestion Prompt</h3>
        <p className="text-xs text-gray-500 max-w-sm font-mono leading-relaxed">
          Input your requirements prompt in Executive Mode and click launch to trigger the deliberation session.
        </p>
      </div>
    );
  }

  switch (activeStage) {
    case 'understanding':
      return <ProblemUnderstanding />;
    case 'planning':
      return <TaskDecomposition />;
    case 'ideas':
      // Let's toggle between IdeaGeneration (generator views) and KnowledgePool depending on whether clustering has occurred
      const stageIndex = ['idle', 'understanding', 'planning', 'ideas', 'clustering', 'fusion', 'discussion', 'judge', 'completed', 'paused'].indexOf(status);
      if (stageIndex >= 4 || status === 'completed') {
        return <KnowledgePool onSelectIdea={onSelectIdea} />;
      }
      return <IdeaGeneration onSelectIdea={onSelectIdea} />;
    case 'clustering':
      return <ClusteringView onSelectIdea={onSelectIdea} />;
    case 'fusion':
      return <FusionView />;
    case 'discussion':
      return <DiscussionView />;
    case 'judge':
      return <JudgeView />;
    case 'final_output':
      return <FinalOutputView />;
    default:
      return <ProblemUnderstanding />;
  }
}
