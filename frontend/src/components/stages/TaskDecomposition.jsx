import React from 'react';
import { Layers, ChevronRight } from 'lucide-react';

export default function TaskDecomposition({ sessionDetail }) {
  if (!sessionDetail) return null;
  const td = sessionDetail.task_decomposition;

  return (
    <div className="stage-view">
      <h3 className="stage-title">Task Decomposition</h3>

      {td ? (
        <div className="decomp-tree">
          {/* Root task */}
          <div className="decomp-root">
            <div className="decomp-root-node">
              <Layers size={16} />
              <span>{td.problem || sessionDetail.user_prompt}</span>
            </div>
          </div>

          {/* Sub-tasks */}
          {td.sub_tasks?.length > 0 && (
            <div className="decomp-children">
              {td.sub_tasks.map((task, i) => (
                <div key={i} className="decomp-task">
                  <ChevronRight size={14} />
                  <div className="decomp-task-content">
                    <div className="decomp-task-title">{task.title || task}</div>
                    {task.description && <div className="decomp-task-desc">{task.description}</div>}
                    {task.suggested_agents?.length > 0 && (
                      <div className="decomp-task-agents">
                        {task.suggested_agents.map((a, j) => (
                          <span key={j} className="agent-tag">{a}</span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="stage-empty">
          <p>Task decomposition belum tersedia. Menunggu proses planning oleh Moderator Agent...</p>
        </div>
      )}
    </div>
  );
}
