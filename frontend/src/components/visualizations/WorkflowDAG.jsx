import React, { useState, useEffect, useRef } from 'react';
import { 
  Search, Sliders, Cpu, Grid, GitBranch, MessageSquare, Award, CheckCircle, Check, Loader2 
} from 'lucide-react';

const STAGES_CONFIG = {
  understanding: { label: 'Problem Understanding', icon: Search, color: '#6a9bcc', colorBg: 'rgba(106, 155, 204, 0.15)' },
  planning: { label: 'Task Planning', icon: Sliders, color: '#788c5d', colorBg: 'rgba(120, 140, 93, 0.15)' },
  ideas: { label: 'Agent Generation', icon: Cpu, color: '#d97757', colorBg: 'rgba(217, 119, 87, 0.15)' },
  clustering: { label: 'Clustering & Rank', icon: Grid, color: '#8b5cf6', colorBg: 'rgba(139, 92, 246, 0.15)' },
  fusion: { label: 'Idea Fusion', icon: GitBranch, color: '#06b6d4', colorBg: 'rgba(6, 182, 212, 0.15)' },
  discussion: { label: 'Cross Discussion', icon: MessageSquare, color: '#f59e0b', colorBg: 'rgba(245, 158, 11, 0.15)' },
  judge: { label: 'Evaluation & Judge', icon: Award, color: '#ec4899', colorBg: 'rgba(236, 72, 153, 0.15)' },
  final_output: { label: 'Final Decision', icon: CheckCircle, color: '#10b981', colorBg: 'rgba(16, 185, 129, 0.15)' },
};

const STAGE_ORDER = ['understanding', 'planning', 'ideas', 'clustering', 'fusion', 'discussion', 'judge', 'final_output'];

export default function WorkflowDAG({ sessionDetail, onStageClick }) {
  const currentStage = sessionDetail?.current_stage || 'understanding';
  const isCompleted = sessionDetail?.status === 'completed';

  const containerRef = useRef(null);
  const nodeRefs = useRef({});
  const [connections, setConnections] = useState([]);

  const getStageStatus = (stageId) => {
    if (isCompleted) return 'completed';
    const currentIdx = STAGE_ORDER.indexOf(currentStage);
    const stageIdx = STAGE_ORDER.indexOf(stageId);
    if (stageIdx < currentIdx) return 'completed';
    if (stageIdx === currentIdx) return 'active';
    return 'pending';
  };

  const getActiveAgents = () => {
    const agentsFromIdeas = Array.from(new Set(sessionDetail?.ideas?.map(i => i.agent_type).filter(Boolean) || []));
    if (agentsFromIdeas.length > 0) return agentsFromIdeas;
    return ['Analyst', 'Researcher', 'Critic', 'Engineer'];
  };

  const getAgentStatus = (agentName) => {
    const stageStatus = getStageStatus('ideas');
    if (stageStatus === 'completed') return 'completed';
    if (stageStatus === 'pending') return 'pending';
    
    // In ideas stage: check if this agent has generated any ideas
    const hasIdeas = sessionDetail?.ideas?.some(i => i.agent_type === agentName);
    return hasIdeas ? 'completed' : 'active';
  };

  const getEdgeStatus = (fromStage, toStage) => {
    const toStatus = getStageStatus(toStage);
    if (toStatus === 'completed') return 'completed';
    if (toStatus === 'active') return 'active';
    
    const fromStatus = getStageStatus(fromStage);
    if (fromStatus === 'completed') return 'active'; // Flow is moving out of completed to pending
    return 'pending';
  };

  // Re-calculate connection line coordinates
  const updateConnections = () => {
    if (!containerRef.current) return;
    const containerRect = containerRef.current.getBoundingClientRect();

    const newConnections = [];

    const getPortCoords = (nodeId, side) => {
      const el = nodeRefs.current[nodeId];
      if (!el) return null;
      const rect = el.getBoundingClientRect();
      const x = rect.left - containerRect.left + (side === 'left' ? 0 : rect.width);
      const y = rect.top - containerRect.top + rect.height / 2;
      return { x, y };
    };

    const addPath = (fromId, toId, status) => {
      const from = getPortCoords(fromId, 'right');
      const to = getPortCoords(toId, 'left');
      if (from && to) {
        newConnections.push({ fromId, toId, from, to, status });
      }
    };

    // Node 1 -> Node 2
    addPath('understanding', 'planning', getEdgeStatus('understanding', 'planning'));

    // Node 2 -> Parallel Agent Nodes
    const agents = getActiveAgents();
    agents.forEach(agent => {
      const agentNodeId = `agent_${agent}`;
      addPath('planning', agentNodeId, getEdgeStatus('planning', 'ideas'));
      // Parallel Agent Nodes -> Node 4 (clustering)
      addPath(agentNodeId, 'clustering', getEdgeStatus('ideas', 'clustering'));
    });

    // Node 4 -> Node 5
    addPath('clustering', 'fusion', getEdgeStatus('clustering', 'fusion'));
    // Node 5 -> Node 6
    addPath('fusion', 'discussion', getEdgeStatus('fusion', 'discussion'));
    // Node 6 -> Node 7
    addPath('discussion', 'judge', getEdgeStatus('discussion', 'judge'));
    // Node 7 -> Node 8
    addPath('judge', 'final_output', getEdgeStatus('judge', 'final_output'));

    setConnections(newConnections);
  };

  useEffect(() => {
    // Wait a brief tick for DOM rendering to complete, then calculate
    const timer = setTimeout(updateConnections, 100);
    
    window.addEventListener('resize', updateConnections);
    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', updateConnections);
    };
  }, [sessionDetail, currentStage]);

  const renderNode = (id, label, icon, color, colorBg, onClickHandler) => {
    const status = getStageStatus(id);
    const IconComponent = icon;
    
    return (
      <div 
        ref={el => nodeRefs.current[id] = el}
        className={`dag-node-new ${status}`}
        style={{ 
          '--node-color': color,
          '--node-color-bg': colorBg
        }}
        onClick={onClickHandler}
      >
        <div className="dag-node-icon-new">
          <IconComponent size={16} />
        </div>
        <div className="dag-node-label-new">{label}</div>
        
        {/* Status badge */}
        {status !== 'pending' && (
          <div className="dag-node-status-badge" style={{ 
            '--status-color': status === 'completed' ? '#10b981' : '#d97757'
          }}>
            {status === 'completed' ? (
              <Check size={10} strokeWidth={3} />
            ) : (
              <Loader2 size={10} strokeWidth={3} style={{ animation: 'spin 1s linear infinite' }} />
            )}
          </div>
        )}
      </div>
    );
  };

  const renderAgentNode = (agentName) => {
    const id = `agent_${agentName}`;
    const status = getAgentStatus(agentName);
    const color = '#d97757'; // Shared ideas generation accent orange
    const colorBg = 'rgba(217, 119, 87, 0.08)';

    return (
      <div 
        key={agentName}
        ref={el => nodeRefs.current[id] = el}
        className={`dag-node-new ${status}`}
        style={{ 
          '--node-color': color,
          '--node-color-bg': colorBg
        }}
        onClick={() => onStageClick && onStageClick('ideas')}
      >
        <div className="dag-node-icon-new">
          <Cpu size={14} />
        </div>
        <div className="dag-node-label-new" style={{ fontSize: '10px' }}>
          {agentName}
        </div>
        
        {status !== 'pending' && (
          <div className="dag-node-status-badge" style={{ 
            '--status-color': status === 'completed' ? '#10b981' : '#d97757'
          }}>
            {status === 'completed' ? (
              <Check size={10} strokeWidth={3} />
            ) : (
              <Loader2 size={10} strokeWidth={3} style={{ animation: 'spin 1s linear infinite' }} />
            )}
          </div>
        )}
      </div>
    );
  };

  const activeAgents = getActiveAgents();

  return (
    <div className="viz-container dag-container-new">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h4 className="viz-title" style={{ margin: 0 }}>Deliberation Pipeline — Directed Acyclic Graph</h4>
        <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
          {isCompleted ? 'Pipeline Complete' : `Stage: ${STAGES_CONFIG[currentStage]?.label || currentStage}`}
        </div>
      </div>

      <div className="dag-canvas-new" ref={containerRef}>
        {/* SVG connection lines */}
        <svg className="dag-svg-canvas">
          <defs>
            <marker
              id="arrow-completed"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#788c5d" />
            </marker>
            <marker
              id="arrow-active"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#d97757" />
            </marker>
            <marker
              id="arrow-pending"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#e4e1d3" />
            </marker>
          </defs>

          {connections.map((conn, idx) => {
            const { from, to, status } = conn;
            // Draw a nice bezier curve from left-to-right
            const dx = Math.abs(to.x - from.x) * 0.4;
            const pathD = `M ${from.x} ${from.y} C ${from.x + dx} ${from.y}, ${to.x - dx} ${to.y}, ${to.x} ${to.y}`;
            
            let strokeColor = '#e4e1d3'; // pending
            let markerId = 'arrow-pending';
            let isFlowing = false;

            if (status === 'completed') {
              strokeColor = '#788c5d';
              markerId = 'arrow-completed';
            } else if (status === 'active') {
              strokeColor = '#d97757';
              markerId = 'arrow-active';
              isFlowing = true;
            }

            return (
              <path 
                key={idx}
                d={pathD}
                stroke={strokeColor}
                strokeWidth="2"
                fill="none"
                markerEnd={`url(#${markerId})`}
                className={isFlowing ? 'dag-path-active' : ''}
              />
            );
          })}
        </svg>

        {/* Nodes Grid */}
        <div className="dag-nodes-grid">
          {/* Column 1: Problem Understanding */}
          <div className="dag-column-new">
            {renderNode(
              'understanding',
              STAGES_CONFIG.understanding.label,
              STAGES_CONFIG.understanding.icon,
              STAGES_CONFIG.understanding.color,
              STAGES_CONFIG.understanding.colorBg,
              () => onStageClick && onStageClick('understanding')
            )}
          </div>

          {/* Column 2: Planning */}
          <div className="dag-column-new">
            {renderNode(
              'planning',
              STAGES_CONFIG.planning.label,
              STAGES_CONFIG.planning.icon,
              STAGES_CONFIG.planning.color,
              STAGES_CONFIG.planning.colorBg,
              () => onStageClick && onStageClick('planning')
            )}
          </div>

          {/* Column 3: Parallel Agent Generators */}
          <div className="dag-column-new" style={{ gap: '12px' }}>
            <div style={{ fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '2px' }}>
              Parallel Generation
            </div>
            {activeAgents.map(agent => renderAgentNode(agent))}
          </div>

          {/* Column 4: Clustering & Rank */}
          <div className="dag-column-new">
            {renderNode(
              'clustering',
              STAGES_CONFIG.clustering.label,
              STAGES_CONFIG.clustering.icon,
              STAGES_CONFIG.clustering.color,
              STAGES_CONFIG.clustering.colorBg,
              () => onStageClick && onStageClick('clustering')
            )}
          </div>

          {/* Column 5: Fusion */}
          <div className="dag-column-new">
            {renderNode(
              'fusion',
              STAGES_CONFIG.fusion.label,
              STAGES_CONFIG.fusion.icon,
              STAGES_CONFIG.fusion.color,
              STAGES_CONFIG.fusion.colorBg,
              () => onStageClick && onStageClick('fusion')
            )}
          </div>

          {/* Column 6: Discussion */}
          <div className="dag-column-new">
            {renderNode(
              'discussion',
              STAGES_CONFIG.discussion.label,
              STAGES_CONFIG.discussion.icon,
              STAGES_CONFIG.discussion.color,
              STAGES_CONFIG.discussion.colorBg,
              () => onStageClick && onStageClick('discussion')
            )}
          </div>

          {/* Column 7: Judge */}
          <div className="dag-column-new">
            {renderNode(
              'judge',
              STAGES_CONFIG.judge.label,
              STAGES_CONFIG.judge.icon,
              STAGES_CONFIG.judge.color,
              STAGES_CONFIG.judge.colorBg,
              () => onStageClick && onStageClick('judge')
            )}
          </div>

          {/* Column 8: Final Output */}
          <div className="dag-column-new">
            {renderNode(
              'final_output',
              STAGES_CONFIG.final_output.label,
              STAGES_CONFIG.final_output.icon,
              STAGES_CONFIG.final_output.color,
              STAGES_CONFIG.final_output.colorBg,
              () => onStageClick && onStageClick('final_output')
            )}
          </div>
        </div>
      </div>

      {/* DAG Stats */}
      <div className="dag-stats" style={{ marginTop: '12px' }}>
        <div className="dag-stat">
          <span className="dag-stat-label">Progress</span>
          <span className="dag-stat-value">
            {STAGE_ORDER.filter(s => getStageStatus(s) === 'completed').length}/{STAGE_ORDER.length}
          </span>
        </div>
        <div className="dag-stat">
          <span className="dag-stat-label">Ideas Generated</span>
          <span className="dag-stat-value">{sessionDetail?.ideas?.length || 0}</span>
        </div>
        <div className="dag-stat">
          <span className="dag-stat-label">Topic Clusters</span>
          <span className="dag-stat-value">{sessionDetail?.clusters?.length || 0}</span>
        </div>
        <div className="dag-stat">
          <span className="dag-stat-label">Agent Collaborators</span>
          <span className="dag-stat-value">{activeAgents.length}</span>
        </div>
      </div>
    </div>
  );
}
