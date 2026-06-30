import React, { useState, useEffect, useRef } from 'react';
import { 
  ZoomIn, ZoomOut, Maximize2, Compass, HelpCircle, Brain 
} from 'lucide-react';

export default function MindmapView({ sessionDetail }) {
  const containerRef = useRef(null);
  const [zoom, setZoom] = useState(0.85);
  const [pan, setPan] = useState({ x: -400, y: -450 }); // Initial center pan
  const [nodePositions, setNodePositions] = useState({});
  const [draggingNode, setDraggingNode] = useState(null);
  const [dragOffset, setDragOffset] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const [panStart, setPanStart] = useState({ x: 0, y: 0 });

  if (!sessionDetail || !sessionDetail.ideas || sessionDetail.ideas.length === 0) {
    return <div className="viz-empty">Belum ada data untuk Mindmap.</div>;
  }

  const clusters = sessionDetail.clusters || [];
  const hasClusters = clusters.length > 0;

  // Build structural representation of Mindmap
  const groups = hasClusters
    ? clusters.map((c, idx) => ({
        id: `cluster_${c.name}_${idx}`,
        name: c.name,
        ideas: c.idea_ids.map(id => sessionDetail.ideas.find(i => i.id === id)).filter(Boolean),
        confidence: c.average_confidence
      }))
    : [{
        id: 'cluster_all',
        name: 'All Ideas',
        ideas: sessionDetail.ideas,
        confidence: sessionDetail.ideas.reduce((a, i) => a + i.confidence, 0) / sessionDetail.ideas.length
      }];

  // Colors for clusters
  const getClusterColor = (idx) => `hsl(${idx * (360 / Math.max(groups.length, 1))}, 65%, 45%)`;

  // Initialize node positions dynamically in a circular pattern
  useEffect(() => {
    const positions = {};
    const centerX = 1000;
    const centerY = 1000;
    positions['center'] = { x: centerX, y: centerY };

    groups.forEach((group, gIdx) => {
      // Calculate cluster positions
      const angle = (gIdx / groups.length) * 2 * Math.PI - Math.PI / 2;
      const radius = 260; // distance from center
      const clusterX = centerX + radius * Math.cos(angle);
      const clusterY = centerY + radius * Math.sin(angle);
      positions[group.id] = { x: clusterX, y: clusterY };

      // Calculate ideas positions relative to their parent cluster
      const ideasToRender = group.ideas.slice(0, 5); // limit to top 5 to prevent visual clutter
      ideasToRender.forEach((idea, iIdx) => {
        const ideaId = `idea_${idea.id}`;
        // Spread ideas outward away from center
        const spreadAngle = angle - Math.PI / 4 + (iIdx / Math.max(ideasToRender.length - 1, 1)) * (Math.PI / 2);
        const ideaRadius = 130; // distance from cluster
        positions[ideaId] = {
          x: clusterX + ideaRadius * Math.cos(spreadAngle),
          y: clusterY + ideaRadius * Math.sin(spreadAngle)
        };
      });
    });

    setNodePositions(positions);

    // Reset pan/zoom on session load
    setZoom(0.85);
    setPan({ x: -400, y: -450 });
  }, [sessionDetail]);

  // Non-passive wheel event handling for zoom
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleWheel = (e) => {
      e.preventDefault();
      const delta = e.deltaY;
      const zoomFactor = 1.1;
      
      setZoom(prev => {
        const nextZoom = delta < 0 ? prev * zoomFactor : prev / zoomFactor;
        return Math.max(0.35, Math.min(2.0, nextZoom));
      });
    };

    container.addEventListener('wheel', handleWheel, { passive: false });
    return () => {
      container.removeEventListener('wheel', handleWheel);
    };
  }, []);

  // Drag and Drop Node logic
  const handleNodeMouseDown = (e, nodeId) => {
    e.stopPropagation();
    setDraggingNode(nodeId);
    const pos = nodePositions[nodeId] || { x: 1000, y: 1000 };
    // clientX/Y needs to be scaled by zoom
    setDragOffset({
      x: e.clientX / zoom - pos.x,
      y: e.clientY / zoom - pos.y
    });
  };

  // Canvas Panning logic
  const handleCanvasMouseDown = (e) => {
    if (e.target.closest('.mm-node')) return; // ignore if dragging node
    setIsPanning(true);
    setPanStart({
      x: e.clientX - pan.x,
      y: e.clientY - pan.y
    });
  };

  const handleMouseMove = (e) => {
    if (draggingNode) {
      setNodePositions(prev => ({
        ...prev,
        [draggingNode]: {
          x: e.clientX / zoom - dragOffset.x,
          y: e.clientY / zoom - dragOffset.y
        }
      }));
    } else if (isPanning) {
      setPan({
        x: e.clientX - panStart.x,
        y: e.clientY - panStart.y
      });
    }
  };

  const handleMouseUp = () => {
    setDraggingNode(null);
    setIsPanning(false);
  };

  const handleReset = () => {
    setZoom(0.85);
    setPan({ x: -400, y: -450 });
  };

  return (
    <div className="viz-container mindmap-view">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
        <h4 className="viz-title" style={{ margin: 0 }}>🧠 Neural Mindmap — Clusters & Branches</h4>
        <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
          {hasClusters ? `${groups.length} clusters` : 'Global view'}
        </div>
      </div>

      <div 
        className="mindmap-canvas-container"
        ref={containerRef}
        onMouseDown={handleCanvasMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {/* Instructions Overlay */}
        <div className="mindmap-instructions">
          <div style={{ fontWeight: 700, marginBottom: '2px' }}>Board Interaktif</div>
          Seret latar belakang untuk memindahkan board.<br />
          Seret lingkaran untuk mengatur ulang posisi.<br />
          Gunakan Scroll Mouse untuk Zoom In/Out.
        </div>

        {/* Zoom Controls */}
        <div className="mindmap-controls">
          <button className="mindmap-btn" onClick={() => setZoom(z => Math.min(2.0, z + 0.1))} title="Zoom In">
            <ZoomIn size={16} />
          </button>
          <button className="mindmap-btn" onClick={() => setZoom(z => Math.max(0.35, z - 0.1))} title="Zoom Out">
            <ZoomOut size={16} />
          </button>
          <button className="mindmap-btn" onClick={handleReset} title="Reset View">
            <Maximize2 size={16} />
          </button>
        </div>

        {/* Outer Workspace Inner */}
        <div 
          className="mindmap-canvas-inner"
          style={{
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`
          }}
        >
          {/* SVG Connector layer */}
          <svg className="mindmap-svg-canvas">
            {Object.keys(nodePositions).length > 0 && groups.map((group, gIdx) => {
              const clusterPos = nodePositions[group.id];
              const centerPos = nodePositions['center'];
              const clusterColor = getClusterColor(gIdx);

              if (!clusterPos || !centerPos) return null;

              // Draw curves from Center -> Cluster
              const midX = (centerPos.x + clusterPos.x) / 2;
              const pathCenterToCluster = `M ${centerPos.x} ${centerPos.y} Q ${midX} ${(centerPos.y + clusterPos.y) / 2 - 40}, ${clusterPos.x} ${clusterPos.y}`;

              return (
                <g key={group.id}>
                  <path 
                    d={pathCenterToCluster}
                    className="mindmap-neural-path active"
                    stroke={clusterColor}
                    opacity="0.4"
                  />
                  
                  {/* Draw curves from Cluster -> Idea */}
                  {group.ideas.slice(0, 5).map(idea => {
                    const ideaId = `idea_${idea.id}`;
                    const ideaPos = nodePositions[ideaId];
                    if (!ideaPos) return null;
                    const pathClusterToIdea = `M ${clusterPos.x} ${clusterPos.y} Q ${(clusterPos.x + ideaPos.x)/2} ${(clusterPos.y + ideaPos.y)/2 + 10}, ${ideaPos.x} ${ideaPos.y}`;

                    return (
                      <path 
                        key={ideaId}
                        d={pathClusterToIdea}
                        className="mindmap-neural-path"
                        stroke={clusterColor}
                        opacity="0.25"
                      />
                    );
                  })}
                </g>
              );
            })}
          </svg>

          {/* HTML Nodes overlay */}
          {Object.keys(nodePositions).length > 0 && (
            <>
              {/* Central Node */}
              {nodePositions['center'] && (
                <div 
                  className="mm-node mm-node-center"
                  style={{
                    left: `${nodePositions['center'].x}px`,
                    top: `${nodePositions['center'].y}px`,
                    transform: 'translate(-50%, -50%)'
                  }}
                  onMouseDown={(e) => handleNodeMouseDown(e, 'center')}
                >
                  <div style={{ display: 'inline-flex', padding: '6px', borderRadius: '50%', background: 'rgba(255,255,255,0.2)', marginBottom: '8px' }}>
                    <Brain size={24} />
                  </div>
                  <div style={{ fontWeight: 800 }}>PROBLEM</div>
                  <div style={{ fontSize: '11px', fontWeight: 500, marginTop: '4px', opacity: 0.9, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                    {sessionDetail.user_prompt || 'Analisis Masalah'}
                  </div>
                </div>
              )}

              {/* Cluster and Idea Nodes */}
              {groups.map((group, gIdx) => {
                const clusterPos = nodePositions[group.id];
                const clusterColor = getClusterColor(gIdx);

                return (
                  <React.Fragment key={group.id}>
                    {/* Cluster Node */}
                    {clusterPos && (
                      <div 
                        className="mm-node mm-node-cluster"
                        style={{
                          left: `${clusterPos.x}px`,
                          top: `${clusterPos.y}px`,
                          transform: 'translate(-50%, -50%)',
                          '--cluster-color': clusterColor
                        }}
                        onMouseDown={(e) => handleNodeMouseDown(e, group.id)}
                      >
                        <div className="mm-cluster-title" style={{ color: clusterColor }}>
                          {group.name}
                        </div>
                        <div className="mm-cluster-meta">
                          {group.ideas.length} ideas · {Math.round(group.confidence * 100)}% conf
                        </div>
                      </div>
                    )}

                    {/* Idea Nodes for this cluster */}
                    {clusterPos && group.ideas.slice(0, 5).map(idea => {
                      const ideaId = `idea_${idea.id}`;
                      const ideaPos = nodePositions[ideaId];

                      if (!ideaPos) return null;

                      return (
                        <div 
                          key={ideaId}
                          className="mm-node mm-node-idea"
                          style={{
                            left: `${ideaPos.x}px`,
                            top: `${ideaPos.y}px`,
                            transform: 'translate(-50%, -50%)',
                            '--idea-color': clusterColor
                          }}
                          onMouseDown={(e) => handleNodeMouseDown(e, ideaId)}
                          title={idea.title}
                        >
                          {idea.title}
                        </div>
                      );
                    })}
                  </React.Fragment>
                );
              })}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
