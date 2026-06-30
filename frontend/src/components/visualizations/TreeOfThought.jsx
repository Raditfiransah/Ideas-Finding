import React, { useState, useEffect, useRef } from 'react';
import { 
  GitBranch, Search, Sliders, Brain, Users, Award, ShieldAlert, ChevronRight, HelpCircle 
} from 'lucide-react';

const colors = ['#d97757', '#6a9bcc', '#788c5d', '#b87333', '#8b5cf6', '#06b6d4', '#f59e0b', '#ec4899'];

export default function TreeOfThought({ sessionDetail }) {
  const [expandedAgents, setExpandedAgents] = useState({});
  const [searchQuery, setSearchQuery] = useState('');
  const [minConfidence, setMinConfidence] = useState(0);

  const containerRef = useRef(null);
  const nodeRefs = useRef({});
  const [connections, setConnections] = useState([]);

  if (!sessionDetail || !sessionDetail.ideas || sessionDetail.ideas.length === 0) {
    return <div className="viz-empty">Belum ada ide untuk ditampilkan di Tree of Thought.</div>;
  }

  // Group ideas by agent_type
  const grouped = {};
  sessionDetail.ideas.forEach(idea => {
    const type = idea.agent_type || 'Unknown';
    if (!grouped[type]) grouped[type] = [];
    grouped[type].push(idea);
  });

  // Apply search query and confidence filter
  const filteredGrouped = {};
  Object.entries(grouped).forEach(([agent, ideas]) => {
    filteredGrouped[agent] = ideas.filter(idea => {
      const matchesSearch = searchQuery.trim() === '' || 
        idea.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (idea.category && idea.category.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (idea.description && idea.description.toLowerCase().includes(searchQuery.toLowerCase()));
      const matchesConf = Math.round(idea.confidence * 100) >= minConfidence;
      return matchesSearch && matchesConf;
    });
  });

  const toggleAgent = (agent) => {
    setExpandedAgents(prev => ({ ...prev, [agent]: !prev[agent] }));
  };

  const updateConnections = () => {
    if (!containerRef.current) return;
    const containerRect = containerRef.current.getBoundingClientRect();
    const newConnections = [];

    const getPortCoords = (refKey, side) => {
      const el = nodeRefs.current[refKey];
      if (!el) return null;
      const rect = el.getBoundingClientRect();
      const x = rect.left - containerRect.left + (side === 'left' ? 0 : rect.width);
      const y = rect.top - containerRect.top + rect.height / 2;
      return { x, y };
    };

    const rootPort = getPortCoords('root', 'right');

    if (rootPort) {
      Object.keys(filteredGrouped).forEach((agent, agentIdx) => {
        const agentKey = `agent_${agent}`;
        const agentPortLeft = getPortCoords(agentKey, 'left');
        const agentPortRight = getPortCoords(agentKey, 'right');
        const color = colors[agentIdx % colors.length];

        // Root -> Agent Line
        if (agentPortLeft) {
          newConnections.push({
            from: rootPort,
            to: agentPortLeft,
            color
          });
        }

        // Agent -> Ideas list Line (if expanded and has ideas)
        if (expandedAgents[agent] && filteredGrouped[agent]?.length > 0) {
          const ideasListKey = `ideas_${agent}`;
          const ideasPortLeft = getPortCoords(ideasListKey, 'left');
          if (agentPortRight && ideasPortLeft) {
            newConnections.push({
              from: agentPortRight,
              to: ideasPortLeft,
              color
            });
          }
        }
      });
    }
    setConnections(newConnections);
  };

  useEffect(() => {
    // Recalculate whenever inputs or layout changes
    const timer = setTimeout(updateConnections, 100);
    window.addEventListener('resize', updateConnections);
    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', updateConnections);
    };
  }, [sessionDetail, expandedAgents, searchQuery, minConfidence]);

  const getConfClass = (val) => {
    if (val >= 75) return 'high';
    if (val >= 50) return 'mid';
    return 'low';
  };

  return (
    <div className="viz-container tree-of-thought">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <h4 className="viz-title" style={{ margin: 0 }}>Tree of Thought — Branching Ideas</h4>
        <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
          Total: {sessionDetail.ideas.length} ideas
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="tot-filters-bar">
        <div className="tot-filter-group">
          <Search size={14} style={{ color: 'var(--text-secondary)' }} />
          <input 
            type="text" 
            placeholder="Cari ide atau kategori..." 
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="tot-input"
          />
        </div>
        <div className="tot-filter-group">
          <Sliders size={14} style={{ color: 'var(--text-secondary)' }} />
          <span>Confidence: Min {minConfidence}%</span>
          <input 
            type="range" 
            min="0" 
            max="100" 
            value={minConfidence}
            onChange={(e) => setMinConfidence(parseInt(e.target.value))}
            className="tot-slider"
          />
        </div>
      </div>

      <div className="tot-layout-wrapper" ref={containerRef}>
        {/* SVG Bezier overlay */}
        <svg className="tot-svg-overlay">
          {connections.map((conn, idx) => {
            const { from, to, color } = conn;
            const dx = Math.abs(to.x - from.x) * 0.45;
            const pathD = `M ${from.x} ${from.y} C ${from.x + dx} ${from.y}, ${to.x - dx} ${to.y}, ${to.x} ${to.y}`;
            return (
              <path 
                key={idx}
                d={pathD}
                stroke={color}
                strokeWidth="2"
                fill="none"
                opacity="0.6"
              />
            );
          })}
        </svg>

        {/* Tree Canvas */}
        <div className="tot-canvas">
          {/* Column 1: Root Node */}
          <div className="tot-root-column">
            <div className="tot-root-card" ref={el => nodeRefs.current['root'] = el}>
              <div style={{ display: 'inline-flex', padding: '6px', borderRadius: '50%', background: 'rgba(219, 119, 87, 0.12)', color: 'var(--color-accent-orange)' }}>
                <Brain size={20} />
              </div>
              <div className="tot-root-title">
                {sessionDetail.user_prompt || 'Problem'}
              </div>
              <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginTop: '6px' }}>
                Root Statement
              </div>
            </div>
          </div>

          {/* Column 2 & 3: Agent Branches & Ideas */}
          <div className="tot-branches-column">
            {Object.entries(filteredGrouped).map(([agent, ideas], agentIdx) => {
              const color = colors[agentIdx % colors.length];
              const isExpanded = expandedAgents[agent];

              return (
                <div key={agent} className="tot-branch-item">
                  {/* Agent Node */}
                  <div 
                    ref={el => nodeRefs.current[`agent_${agent}`] = el}
                    className={`tot-agent-card ${isExpanded ? 'expanded' : ''}`}
                    onClick={() => toggleAgent(agent)}
                    style={{ '--branch-color': color }}
                  >
                    <div className="tot-agent-icon-wrapper">
                      <Users size={14} />
                    </div>
                    <span className="tot-agent-name">{agent}</span>
                    <span className="tot-agent-count">
                      {ideas.length} ide {ideas.length !== grouped[agent].length && `(${grouped[agent].length})`}
                    </span>
                    <span className="tot-agent-toggle">
                      {isExpanded ? '−' : '+'}
                    </span>
                  </div>

                  {/* Ideas list (expanded) */}
                  {isExpanded && ideas.length > 0 && (
                    <div 
                      ref={el => nodeRefs.current[`ideas_${agent}`] = el}
                      className="tot-ideas-list"
                    >
                      {ideas.map((idea) => {
                        const confPct = Math.round(idea.confidence * 100);
                        const confClass = getConfClass(confPct);

                        return (
                          <div 
                            key={idea.id}
                            className="tot-idea-card-new"
                            style={{ '--branch-color': color }}
                          >
                            <div className="tot-idea-header">
                              <div className="tot-idea-title-new" title={idea.title}>
                                {idea.title}
                              </div>
                              <div className={`tot-idea-conf-badge ${confClass}`}>
                                {confPct}%
                              </div>
                            </div>
                            
                            <div className="tot-idea-meta">
                              {idea.category && (
                                <span style={{ background: '#f5f5f5', padding: '2px 6px', borderRadius: '4px', fontWeight: 600 }}>
                                  {idea.category}
                                </span>
                              )}
                              <span>By {idea.agent_name || agent}</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Empty state when expanded but filtered to 0 */}
                  {isExpanded && ideas.length === 0 && (
                    <div 
                      ref={el => nodeRefs.current[`ideas_${agent}`] = el}
                      style={{ 
                        padding: '12px 20px', 
                        borderRadius: '8px', 
                        border: '1px dashed var(--border-subtle)', 
                        background: '#faf9f6', 
                        color: 'var(--text-secondary)',
                        fontSize: '11px',
                        zIndex: 5,
                        minWidth: '200px'
                      }}
                    >
                      Tidak ada ide yang cocok filter.
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
