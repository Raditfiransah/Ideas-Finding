import React, { useState, useEffect, useRef } from 'react';
import { 
  Play, Pause, Compass, Layers, AlertTriangle, CheckCircle, 
  HelpCircle, Cpu, FileText, ChevronRight, X, Clock, Database,
  ArrowRight, Sparkles, Sliders, BarChart2, Plus, MessageSquare,
  Settings, Users, ShieldAlert, Award, Grid, RefreshCw
} from 'lucide-react';

const API_BASE = 'http://localhost:8000/api/v1';
const WS_BASE = 'ws://localhost:8000/ws';

export default function App() {
  const [viewMode, setViewMode] = useState('executive'); // 'executive' | 'expert'
  const [prompt, setPrompt] = useState('');
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sessionDetail, setSessionDetail] = useState(null);
  const [selectedIdea, setSelectedIdea] = useState(null);
  const [activeTab, setActiveTab] = useState('ideas'); // 'ideas' | 'clusters' | 'timeline' | 'judgment'
  
  // Real-time debate history
  const [timelineEvents, setTimelineEvents] = useState([]);
  const [expandedClusters, setExpandedClusters] = useState({});
  const [ideaFilter, setIdeaFilter] = useState('all'); // 'all' | agent_type
  
  // Agent configuration dialog state
  const [showSettings, setShowSettings] = useState(false);
  const [allAgents, setAllAgents] = useState([]);
  
  // Agent real-time progress state
  const [agentStatuses, setAgentStatuses] = useState({
    analyst: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    engineer: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    researcher: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    critic: { status: 'waiting', progress: 0, message: 'Menunggu...' }
  });

  const wsRef = useRef(null);

  // Fetch initial data
  useEffect(() => {
    fetchSessions();
    fetchAgents();
  }, []);

  // Poll timeline when tab changes or session updates
  useEffect(() => {
    if (activeSessionId && activeTab === 'timeline') {
      fetchTimeline(activeSessionId);
    }
  }, [activeSessionId, activeTab]);

  const fetchSessions = async () => {
    try {
      const res = await fetch(`${API_BASE}/sessions`);
      if (res.ok) {
        const data = await res.json();
        setSessions(data);
      }
    } catch (e) {
      console.error('Failed to fetch sessions:', e);
    }
  };

  const fetchAgents = async () => {
    try {
      const res = await fetch(`${API_BASE}/agents`);
      if (res.ok) {
        const data = await res.json();
        setAllAgents(data);
      }
    } catch (e) {
      console.error('Failed to fetch agents:', e);
    }
  };

  const fetchTimeline = async (sessionId) => {
    try {
      const res = await fetch(`${API_BASE}/history/timeline/${sessionId}`);
      if (res.ok) {
        const data = await res.json();
        setTimelineEvents(data);
      }
    } catch (e) {
      console.error('Failed to fetch timeline:', e);
    }
  };

  const updateAgentConfig = async (agentId, updates) => {
    try {
      const res = await fetch(`${API_BASE}/agents/${agentId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updates)
      });
      if (res.ok) {
        fetchAgents(); // Refresh settings registry representation
      }
    } catch (e) {
      console.error('Failed to update agent config:', e);
    }
  };

  const loadSession = async (sessionId) => {
    try {
      if (wsRef.current) {
        wsRef.current.close();
      }

      const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
      if (res.ok) {
        const data = await res.json();
        setSessionDetail(data);
        setActiveSessionId(sessionId);
        setSelectedIdea(null);
        setTimelineEvents([]);
        
        // Load initial timeline events
        fetchTimeline(sessionId);

        // Reset progress bar statuses
        if (data.status === 'completed') {
          setAgentStatuses({
            analyst: { status: 'done', progress: 1, message: 'Selesai.' },
            engineer: { status: 'done', progress: 1, message: 'Selesai.' },
            researcher: { status: 'done', progress: 1, message: 'Selesai.' },
            critic: { status: 'done', progress: 1, message: 'Selesai.' }
          });
        } else if (data.status === 'running') {
          connectWebSocket(sessionId);
        } else {
          setAgentStatuses({
            analyst: { status: 'waiting', progress: 0, message: 'Menunggu...' },
            engineer: { status: 'waiting', progress: 0, message: 'Menunggu...' },
            researcher: { status: 'waiting', progress: 0, message: 'Menunggu...' },
            critic: { status: 'waiting', progress: 0, message: 'Menunggu...' }
          });
        }
      }
    } catch (e) {
      console.error('Failed to load session:', e);
    }
  };

  const connectWebSocket = (sessionId) => {
    const clientId = `client_${Math.random().toString(36).substring(7)}`;
    const ws = new WebSocket(`${WS_BASE}/${sessionId}/${clientId}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      
      if (msg.type === 'stage.started') {
        setSessionDetail(prev => ({
          ...prev,
          status: 'running',
          current_stage: msg.stage
        }));
      } 
      else if (msg.type === 'agent.status_changed') {
        setAgentStatuses(prev => ({
          ...prev,
          [msg.agent_id]: {
            status: msg.status,
            progress: msg.progress,
            message: msg.message || 'Thinking...'
          }
        }));
      } 
      else if (msg.type === 'agent.idea_generated') {
        setSessionDetail(prev => {
          if (!prev) return prev;
          const exists = prev.ideas.some(i => i.id === msg.idea.id);
          if (exists) return prev;
          
          return {
            ...prev,
            ideas: [...prev.ideas, {
              id: msg.idea.id,
              agent_type: msg.agent_id.charAt(0).toUpperCase() + msg.agent_id.slice(1),
              title: msg.idea.title,
              summary: msg.idea.summary,
              confidence: msg.idea.confidence,
              advantages: [],
              disadvantages: [],
              risks: [],
              assumptions: [],
              required_resources: [],
              references: []
            }]
          };
        });
      } 
      else if (msg.type === 'stage.completed') {
        loadSession(sessionId);
      } 
      else if (msg.type === 'session.completed') {
        setSessionDetail(prev => ({
          ...prev,
          status: 'completed',
          final_output: msg.data
        }));
        setAgentStatuses({
          analyst: { status: 'done', progress: 1, message: 'Selesai.' },
          engineer: { status: 'done', progress: 1, message: 'Selesai.' },
          researcher: { status: 'done', progress: 1, message: 'Selesai.' },
          critic: { status: 'done', progress: 1, message: 'Selesai.' }
        });
        fetchSessions();
      }
    };
  };

  const handleStartDeliberation = async () => {
    if (!prompt.trim()) return;

    try {
      const resSession = await fetch(`${API_BASE}/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_prompt: prompt })
      });

      if (!resSession.ok) throw new Error('Failed to create session');
      const session = await resSession.json();
      
      setSessions(prev => [session, ...prev]);
      setActiveSessionId(session.id);
      setSessionDetail({
        id: session.id,
        user_prompt: prompt,
        status: 'running',
        ideas: [],
        clusters: [],
        final_output: null
      });
      setSelectedIdea(null);
      setPrompt('');

      connectWebSocket(session.id);

      await fetch(`${API_BASE}/sessions/${session.id}/start`, {
        method: 'POST'
      });

    } catch (e) {
      console.error('Error starting deliberation:', e);
    }
  };

  const toggleCluster = (id) => {
    setExpandedClusters(prev => ({
      ...prev,
      [id]: !prev[id]
    }));
  };

  const getStageStep = () => {
    if (!sessionDetail) return 0;
    if (sessionDetail.status === 'completed') return 6;
    
    switch (sessionDetail.current_stage) {
      case 'understanding': return 1;
      case 'planning': return 2;
      case 'generating': return 3;
      case 'normalizing':
      case 'deduplicating':
      case 'clustering':
      case 'ranking': return 4;
      case 'reviewing':
      case 'reflecting':
      case 'fusing':
      case 'consensus': return 5;
      case 'judging': return 6;
      default: return 0;
    }
  };

  const currentStep = getStageStep();

  return (
    <div className="app-container">
      {/* App Header */}
      <header className="app-header">
        <div className="logo-section">
          <div className="logo-badge">Δ</div>
          <div className="logo-text">AI Deliberation Studio</div>
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {sessionDetail && (
            <div className="mode-toggle">
              <button 
                className={`toggle-btn ${viewMode === 'executive' ? 'active' : ''}`}
                onClick={() => setViewMode('executive')}
              >
                Executive Mode
              </button>
              <button 
                className={`toggle-btn ${viewMode === 'expert' ? 'active' : ''}`}
                onClick={() => setViewMode('expert')}
              >
                Deliberation Studio
              </button>
            </div>
          )}
          
          <button 
            className="toggle-btn"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', border: '1px solid var(--border-subtle)' }}
            onClick={() => setShowSettings(true)}
          >
            <Settings size={15} /> Configure Panel ({allAgents.filter(a => a.enabled).length})
          </button>
        </div>
      </header>

      {/* Main Container */}
      <div className="main-workspace">
        
        {/* Left Sidebar - Session History */}
        <aside className="left-sidebar">
          <div>
            <button 
              className="start-btn" 
              style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}
              onClick={() => {
                setActiveSessionId(null);
                setSessionDetail(null);
                setSelectedIdea(null);
              }}
            >
              <Plus size={16} /> New Session
            </button>
          </div>
          
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div className="sidebar-title">Riwayat Rapat</div>
            {sessions.map(s => (
              <div 
                key={s.id} 
                className={`session-item ${activeSessionId === s.id ? 'active' : ''}`}
                onClick={() => loadSession(s.id)}
              >
                <div className="session-title">{s.user_prompt}</div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '4px' }}>
                  <span className="session-status-badge">{s.status}</span>
                  <span className="session-status-badge" style={{ fontSize: '10px' }}>
                    {new Date(s.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </aside>

        {/* Middle Canvas Section */}
        <main className="workspace-canvas">
          
          {/* Active Deliberation Status */}
          {sessionDetail && (
            <div className="pipeline-navigator">
              <div className={`pipeline-step ${currentStep >= 1 ? 'completed' : ''} ${currentStep === 1 ? 'active' : ''}`}>
                <div className="step-indicator">1</div>
                <span>Problem Understanding</span>
              </div>
              <ChevronRight size={14} />
              
              <div className={`pipeline-step ${currentStep >= 2 ? 'completed' : ''} ${currentStep === 2 ? 'active' : ''}`}>
                <div className="step-indicator">2</div>
                <span>Task Planning</span>
              </div>
              <ChevronRight size={14} />
              
              <div className={`pipeline-step ${currentStep >= 3 ? 'completed' : ''} ${currentStep === 3 ? 'active' : ''}`}>
                <div className="step-indicator">3</div>
                <span>Idea Generation</span>
              </div>
              <ChevronRight size={14} />
              
              <div className={`pipeline-step ${currentStep >= 4 ? 'completed' : ''} ${currentStep === 4 ? 'active' : ''}`}>
                <div className="step-indicator">4</div>
                <span>Clustering & Rank</span>
              </div>
              <ChevronRight size={14} />
              
              <div className={`pipeline-step ${currentStep >= 5 ? 'completed' : ''} ${currentStep === 5 ? 'active' : ''}`}>
                <div className="step-indicator">5</div>
                <span>Consensus Building</span>
              </div>
              <ChevronRight size={14} />
              
              <div className={`pipeline-step ${currentStep >= 6 ? 'completed' : ''} ${currentStep === 6 ? 'active' : ''}`}>
                <div className="step-indicator">6</div>
                <span>Consensus Judge</span>
              </div>
            </div>
          )}

          {/* Running State - Agents progress dashboard */}
          {sessionDetail && sessionDetail.status === 'running' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontFamily: 'var(--font-heading)' }}>Proses Diskusi Dewan Pakar</h3>
              <div className="agents-grid">
                {Object.entries(agentStatuses).map(([agentId, data]) => (
                  <div key={agentId} className="agent-card">
                    <div className="agent-header">
                      <div className="agent-info">
                        <div className="agent-avatar">
                          {agentId.charAt(0).toUpperCase()}
                        </div>
                        <div className="agent-name" style={{ textTransform: 'capitalize' }}>
                          {agentId} Agent
                        </div>
                      </div>
                      <span className={`agent-badge ${data.status}`}>
                        {data.status}
                      </span>
                    </div>
                    <div className="agent-progress-bar">
                      <div className="agent-progress-fill" style={{ width: `${data.progress * 100}%` }}></div>
                    </div>
                    <div className="agent-message">{data.message}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Main Content Conditional Switch */}
          {!sessionDetail ? (
            // Prompt Intake Form
            <div className="prompt-box-card" style={{ maxWidth: '720px', margin: '60px auto 0' }}>
              <div className="prompt-title-section">
                <h2 style={{ fontSize: '24px', fontFamily: 'var(--font-heading)' }}>Mulai Rapat Dewan Pakar AI</h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14.5px', fontFamily: 'var(--font-body)' }}>
                  Jelaskan masalah kompleks yang sedang Anda hadapi. Panel agent kami akan melakukan investigasi, 
                  berdebat, merancang beberapa ide solusi independen, lalu menyatukannya menjadi rekomendasi keputusan final.
                </p>
              </div>
              
              <div className="input-container">
                <textarea 
                  placeholder="Ketik masalah Anda di sini... (contoh: Merancang arsitektur sistem rekomendasi game yang handal)"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                />
                <button className="start-btn" onClick={handleStartDeliberation}>
                  Jalankan Sesi
                </button>
              </div>
              
              <div style={{ marginTop: '12px' }}>
                <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-secondary)' }}>CONTOH TOPIK DISKUSI:</span>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '6px' }}>
                  {[
                    "Bagaimana merancang sistem rekomendasi game yang akurat?",
                    "Membangun arsitektur deteksi fraud transaksi real-time",
                    "Strategi migrasi cloud database dengan zero-downtime"
                  ].map((ex, idx) => (
                    <button 
                      key={idx} 
                      style={{ 
                        border: '1px solid var(--border-subtle)', 
                        background: 'white', 
                        padding: '6px 12px', 
                        borderRadius: 'var(--radius-full)', 
                        fontSize: '12px',
                        cursor: 'pointer',
                        color: 'var(--text-primary)'
                      }}
                      onClick={() => setPrompt(ex)}
                    >
                      {ex}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            // Active Session Details
            viewMode === 'executive' ? (
              // EXECUTIVE SUMMARY VIEW
              <div className="executive-view-container">
                {sessionDetail.final_output ? (
                  <div className="summary-card">
                    <div className="summary-card-header">
                      <span style={{ color: 'var(--color-accent-orange)', fontSize: '12px', fontWeight: 'bold', textTransform: 'uppercase' }}>
                        Keputusan Final Dewan Pakar (Confidence {Math.round(sessionDetail.final_output.confidence * 100)}%)
                      </span>
                      <h2 className="solution-title">{sessionDetail.final_output.selected_solution.title}</h2>
                    </div>
                    
                    <div className="summary-divider"></div>
                    
                    <div>
                      <h4 style={{ marginBottom: '6px' }}>Ringkasan Eksekutif</h4>
                      <p style={{ fontFamily: 'var(--font-body)', fontSize: '16px', color: '#333' }}>
                        {sessionDetail.final_output.executive_summary}
                      </p>
                    </div>

                    <div style={{ marginTop: '20px' }}>
                      <h4 style={{ marginBottom: '6px' }}>Pilihan Arsitektur</h4>
                      <p style={{ fontFamily: 'var(--font-ui)', fontSize: '14.5px', color: '#444' }}>
                        {sessionDetail.final_output.selected_solution.architecture}
                      </p>
                      <ul style={{ paddingLeft: '16px', fontSize: '14px', marginTop: '8px', color: '#555' }}>
                        {sessionDetail.final_output.selected_solution.key_features?.map((f, idx) => (
                          <li key={idx} style={{ marginBottom: '4px' }}>{f}</li>
                        ))}
                      </ul>
                    </div>

                    <div style={{ marginTop: '20px' }}>
                      <h4 style={{ marginBottom: '6px' }}>Alasan Keputusan Utama</h4>
                      <p style={{ fontFamily: 'var(--font-body)', fontSize: '15px', color: '#555' }}>
                        {sessionDetail.final_output.reason}
                      </p>
                    </div>

                    <div className="summary-divider"></div>

                    <div className="section-grid-2">
                      <div>
                        <h4 style={{ marginBottom: '12px' }}>Rencana Implementasi Phased</h4>
                        {sessionDetail.final_output.implementation_plan.map(p => (
                          <div key={p.phase} className="plan-phase-card">
                            <span className="phase-number">{p.phase} (Target: {p.timeline})</span>
                            <ul style={{ paddingLeft: '16px', fontSize: '13px', marginTop: '4px' }}>
                              {p.deliverables.map((t, idx) => <li key={idx}>{t}</li>)}
                            </ul>
                          </div>
                        ))}
                      </div>

                      <div>
                        <h4 style={{ marginBottom: '12px' }}>Mitigasi Risiko Utama</h4>
                        {sessionDetail.final_output.potential_risks.map((r, idx) => (
                          <div key={idx} className="risk-item-row">
                            <div style={{ display: 'flex', justify_content: 'space-between', alignItems: 'center' }}>
                              <span style={{ fontWeight: '600', fontSize: '13.5px' }}>{r.risk}</span>
                              <span className="risk-severity-badge" style={{
                                padding: '2px 8px',
                                borderRadius: '4px',
                                fontSize: '11px',
                                background: r.severity.toLowerCase() === 'high' ? '#fee2e2' : '#fef3c7',
                                color: r.severity.toLowerCase() === 'high' ? '#991b1b' : '#92400e'
                              }}>{r.severity}</span>
                            </div>
                            <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                              <b>Mitigasi:</b> {r.mitigation}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="summary-card" style={{ textAlign: 'center', padding: '60px' }}>
                    <div style={{ fontSize: '24px', color: 'var(--text-secondary)' }}>Menunggu Solusi Final Dirumuskan...</div>
                    <p style={{ marginTop: '10px', color: 'var(--text-secondary)', fontSize: '14px' }}>
                      Saat ini dewan pakar sedang melakukan perdebatan, clustering ide, dan perumusan konsensus.
                    </p>
                  </div>
                )}
              </div>
            ) : (
              // EXPERT VIEW - DELIBERATION STUDIO
              <div className="ideas-canvas">
                {/* Tabs */}
                <div style={{ display: 'flex', borderBottom: '1px solid var(--border-subtle)', gap: '16px' }}>
                  <button 
                    style={{ 
                      padding: '10px 16px', 
                      background: 'transparent', 
                      border: 'none', 
                      borderBottom: activeTab === 'ideas' ? '2px solid var(--color-accent-orange)' : 'none',
                      fontWeight: activeTab === 'ideas' ? '600' : 'normal',
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                    onClick={() => setActiveTab('ideas')}
                  >
                    Knowledge Pool Canvas ({sessionDetail.ideas.length} Ide)
                  </button>
                  <button 
                    style={{ 
                      padding: '10px 16px', 
                      background: 'transparent', 
                      border: 'none', 
                      borderBottom: activeTab === 'clusters' ? '2px solid var(--color-accent-orange)' : 'none',
                      fontWeight: activeTab === 'clusters' ? '600' : 'normal',
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                    onClick={() => setActiveTab('clusters')}
                  >
                    Thematic Clusters ({sessionDetail.clusters.length} Cluster)
                  </button>
                  <button 
                    style={{ 
                      padding: '10px 16px', 
                      background: 'transparent', 
                      border: 'none', 
                      borderBottom: activeTab === 'timeline' ? '2px solid var(--color-accent-orange)' : 'none',
                      fontWeight: activeTab === 'timeline' ? '600' : 'normal',
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                    onClick={() => setActiveTab('timeline')}
                  >
                    Debates & Timeline ({timelineEvents.length} Event)
                  </button>
                  <button 
                    style={{ 
                      padding: '10px 16px', 
                      background: 'transparent', 
                      border: 'none', 
                      borderBottom: activeTab === 'judgment' ? '2px solid var(--color-accent-orange)' : 'none',
                      fontWeight: activeTab === 'judgment' ? '600' : 'normal',
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                    onClick={() => setActiveTab('judgment')}
                  >
                    Panel Judgment & Candidates
                  </button>
                </div>

                {/* Tab content */}
                {activeTab === 'ideas' && (
                  <div>
                    {/* Filter controls */}
                    <div style={{ display: 'flex', gap: '8px', margin: '16px 0', overflowX: 'auto', paddingBottom: '4px' }}>
                      <button 
                        style={{
                          background: ideaFilter === 'all' ? '#eef2f6' : 'white',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '12px',
                          padding: '6px 12px',
                          fontSize: '12px',
                          cursor: 'pointer'
                        }}
                        onClick={() => setIdeaFilter('all')}
                      >
                        All Experts
                      </button>
                      {Array.from(new Set(sessionDetail.ideas.map(i => i.agent_type))).map(type => (
                        <button 
                          key={type}
                          style={{
                            background: ideaFilter === type ? '#eef2f6' : 'white',
                            border: '1px solid var(--border-subtle)',
                            borderRadius: '12px',
                            padding: '6px 12px',
                            fontSize: '12px',
                            cursor: 'pointer'
                          }}
                          onClick={() => setIdeaFilter(type)}
                        >
                          {type}
                        </button>
                      ))}
                    </div>

                    <div className="ideas-grid">
                      {sessionDetail.ideas
                        .filter(idea => ideaFilter === 'all' || idea.agent_type === ideaFilter)
                        .map(idea => (
                          <div 
                            key={idea.id} 
                            className={`idea-card ${selectedIdea?.id === idea.id ? 'active' : ''}`}
                            onClick={() => setSelectedIdea(idea)}
                          >
                            <div className="idea-header">
                              <span style={{ fontSize: '11px', background: '#f5efe6', padding: '2px 8px', borderRadius: '8px', fontWeight: 'bold' }}>
                                {idea.agent_type}
                              </span>
                              {idea.status === 'duplicate' && (
                                <span style={{ fontSize: '10px', background: '#fee2e2', color: '#b91c1c', padding: '2px 8px', borderRadius: '8px', fontWeight: 'bold' }}>
                                  Duplicate
                                </span>
                              )}
                            </div>
                            <div className="idea-title" style={{ marginTop: '8px' }}>{idea.title}</div>
                            <div className="confidence-bar">
                              <span>Confidence</span>
                              <div className="confidence-track">
                                <div className="confidence-fill" style={{ width: `${idea.confidence * 100}%` }}></div>
                              </div>
                              <span>{Math.round(idea.confidence * 100)}%</span>
                            </div>
                            <div className="idea-summary">{idea.summary}</div>
                            
                            {/* Display weighted scores if available */}
                            {idea.raw_output?.ranking_metrics && (
                              <div style={{ fontSize: '11px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px', background: '#faf9f6', padding: '8px', borderRadius: '4px', marginTop: '8px' }}>
                                <div>Novelty: {Math.round(idea.raw_output.ranking_metrics.novelty * 10)}/10</div>
                                <div>Feas: {Math.round(idea.raw_output.ranking_metrics.feasibility * 10)}/10</div>
                                <div>Scal: {Math.round(idea.raw_output.ranking_metrics.scalability * 10)}/10</div>
                                <div>Cost Ef: {Math.round(idea.raw_output.ranking_metrics.cost_efficiency * 10)}/10</div>
                              </div>
                            )}

                            <div className="idea-footer-stats" style={{ marginTop: '12px' }}>
                              <span>Category: {idea.category || 'General'}</span>
                            </div>
                          </div>
                        ))}
                    </div>
                  </div>
                )}

                {activeTab === 'clusters' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '16px' }}>
                    {sessionDetail.clusters.map(cluster => {
                      const isExpanded = !!expandedClusters[cluster.id];
                      return (
                        <div key={cluster.id} style={{ background: 'white', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', overflow: 'hidden' }}>
                          <div 
                            style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px 20px', cursor: 'pointer', background: '#faf9f6' }}
                            onClick={() => toggleCluster(cluster.id)}
                          >
                            <div>
                              <h4 style={{ fontSize: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                🗂️ {cluster.name} <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>({cluster.idea_ids.length} ide)</span>
                              </h4>
                              <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>{cluster.description}</p>
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                              <span style={{ fontSize: '12px', background: '#f5efe6', padding: '4px 10px', borderRadius: '12px', fontWeight: '500' }}>
                                Avg Confidence: {Math.round(cluster.average_confidence * 100)}%
                              </span>
                              <ChevronRight size={16} style={{ transform: isExpanded ? 'rotate(90deg)' : 'none', transition: 'transform 0.2s' }} />
                            </div>
                          </div>
                          
                          {isExpanded && (
                            <div style={{ padding: '20px', borderTop: '1px solid var(--border-subtle)', display: 'grid', gridTemplateColumns: '1fr', gap: '8px' }}>
                              {cluster.idea_ids.map(id => {
                                const matchingIdea = sessionDetail.ideas.find(i => i.id === id);
                                return matchingIdea ? (
                                  <div 
                                    key={id} 
                                    style={{ 
                                      border: '1px solid var(--border-subtle)', 
                                      borderRadius: 'var(--radius-sm)', 
                                      padding: '10px 14px', 
                                      fontSize: '13px',
                                      background: 'white',
                                      cursor: 'pointer',
                                      display: 'flex',
                                      justifyContent: 'space-between',
                                      alignItems: 'center'
                                    }}
                                    onClick={() => {
                                      setSelectedIdea(matchingIdea);
                                      setActiveTab('ideas');
                                    }}
                                  >
                                    <div>
                                      <strong>{matchingIdea.title}</strong> 
                                      <span style={{ color: 'var(--text-secondary)', marginLeft: '8px' }}>({matchingIdea.agent_type})</span>
                                    </div>
                                    <span style={{ fontSize: '12px', color: 'var(--color-accent-orange)', fontWeight: 'bold' }}>
                                      {Math.round(matchingIdea.confidence * 100)}%
                                    </span>
                                  </div>
                                ) : null;
                              })}
                            </div>
                          )}
                        </div>
                      );
                    })}
                    {sessionDetail.clusters.length === 0 && (
                      <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>Belum ada clustering ide terbentuk.</div>
                    )}
                  </div>
                )}

                {activeTab === 'timeline' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '16px' }}>
                    {timelineEvents.map((evt, idx) => (
                      <div 
                        key={evt.id || idx}
                        style={{
                          background: evt.event_type === 'fusion' ? '#fcfaf2' : 'white',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '12px',
                          padding: '16px',
                          display: 'flex',
                          gap: '12px'
                        }}
                      >
                        <div style={{
                          background: evt.event_type === 'fusion' ? '#d97757' : '#6a9bcc',
                          color: 'white',
                          width: '32px',
                          height: '32px',
                          borderRadius: '50%',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontWeight: 'bold',
                          fontSize: '12px',
                          textTransform: 'uppercase',
                          flexShrink: 0
                        }}>
                          {evt.actor.charAt(0)}
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span style={{ fontWeight: 'bold', textTransform: 'capitalize', fontSize: '13.5px' }}>
                              {evt.actor}
                            </span>
                            <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                              Round {evt.round_number}
                            </span>
                          </div>
                          <p style={{ marginTop: '6px', fontSize: '13.5px', color: '#333', whiteSpace: 'pre-wrap', fontFamily: 'var(--font-body)' }}>
                            {evt.content}
                          </p>
                        </div>
                      </div>
                    ))}
                    {timelineEvents.length === 0 && (
                      <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                        Belum ada diskusi kritik yang terekam. Jalankan deliberasi terlebih dahulu.
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'judgment' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', marginTop: '16px' }}>
                    {sessionDetail.final_output ? (
                      <>
                        <div style={{ background: '#fcfaf2', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '20px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Award size={20} style={{ color: 'var(--color-accent-orange)' }} />
                            <h4 style={{ color: 'var(--color-accent-orange)' }}>Keputusan Final Judge</h4>
                          </div>
                          <div style={{ fontWeight: 'bold', fontSize: '18px', marginTop: '8px' }}>
                            {sessionDetail.final_output.selected_solution.title}
                          </div>
                          <p style={{ marginTop: '8px', fontFamily: 'var(--font-body)', fontSize: '14.5px', color: '#333' }}>
                            <b>Alasan: </b>{sessionDetail.final_output.reason}
                          </p>
                        </div>
                        
                        <div>
                          <h4 style={{ marginBottom: '12px' }}>Kandidat Solusi Alternatif (Rejected Alternatives)</h4>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                            {sessionDetail.final_output.alternative_solutions.map((alt, idx) => (
                              <div key={idx} style={{ background: 'white', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                                <div style={{ fontWeight: '600' }}>{alt}</div>
                                <div style={{ fontSize: '13px', color: '#b91c1c', marginTop: '6px', background: '#fee2e2', padding: '8px', borderRadius: '4px' }}>
                                  <b>Kritik Evaluasi:</b> Dievaluasi sebagai alternatif.
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </>
                    ) : (
                      <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>Menunggu keputusan Judge dirumuskan...</div>
                    )}
                  </div>
                )}
              </div>
            )
          )}
        </main>

        {/* Right Side Detail Panel & Stats */}
        <aside className="detail-side-panel">
          {selectedIdea ? (
            <div>
              <div className="panel-header">
                <div>
                  <span className="idea-meta">{selectedIdea.agent_type} Idea</span>
                  <h3 style={{ fontSize: '18px', marginTop: '4px' }}>{selectedIdea.title}</h3>
                </div>
                <button className="close-btn" onClick={() => setSelectedIdea(null)}>
                  <X size={18} />
                </button>
              </div>
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '16px' }}>
                <div>
                  <div className="detail-section-title">Confidence Rating</div>
                  <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '4px' }}>
                    {Math.round(selectedIdea.confidence * 100)}%
                  </div>
                </div>

                <div>
                  <div className="detail-section-title">Summary</div>
                  <p className="detail-text-block" style={{ marginTop: '4px' }}>{selectedIdea.summary}</p>
                </div>

                <div>
                  <div className="detail-section-title">Reasoning & logic</div>
                  <p className="detail-text-block" style={{ marginTop: '4px' }}>{selectedIdea.reasoning}</p>
                </div>

                {selectedIdea.advantages && selectedIdea.advantages.length > 0 && (
                  <div>
                    <div className="detail-section-title">Kelebihan</div>
                    <ul className="detail-list" style={{ marginTop: '6px' }}>
                      {selectedIdea.advantages.map((adv, idx) => <li key={idx}>{adv}</li>)}
                    </ul>
                  </div>
                )}

                {selectedIdea.disadvantages && selectedIdea.disadvantages.length > 0 && (
                  <div>
                    <div className="detail-section-title">Kekurangan</div>
                    <ul className="detail-list" style={{ marginTop: '6px' }}>
                      {selectedIdea.disadvantages.map((dis, idx) => <li key={idx}>{dis}</li>)}
                    </ul>
                  </div>
                )}

                {selectedIdea.risks && selectedIdea.risks.length > 0 && (
                  <div>
                    <div className="detail-section-title">Risiko Teridentifikasi</div>
                    <div style={{ marginTop: '6px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {selectedIdea.risks.map((r, idx) => (
                        <div key={idx} style={{ fontSize: '13px', background: 'var(--color-light)', padding: '8px', borderRadius: '4px' }}>
                          <div style={{ fontWeight: '600' }}>⚠️ {r.risk || r}</div>
                          {r.mitigation && <div style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>Mitigasi: {r.mitigation}</div>}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            // Session Deliberation Stats Panel
            <div>
              <div className="panel-header">
                <h3 style={{ fontSize: '16px' }}>Deliberation Metadata</h3>
              </div>
              
              {sessionDetail ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', marginTop: '16px' }}>
                  <div style={{ background: '#faf9f6', padding: '16px', borderRadius: '12px', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 'bold' }}>Session ID</div>
                    <div style={{ fontSize: '11px', fontFamily: 'var(--font-mono)', marginTop: '4px', overflowWrap: 'break-word' }}>{sessionDetail.id}</div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                    <div style={{ background: '#faf9f6', padding: '12px', borderRadius: '8px' }}>
                      <div style={{ fontSize: '20px', fontWeight: 'bold' }}>{sessionDetail.ideas.length}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Total Ideas Pool</div>
                    </div>
                    <div style={{ background: '#faf9f6', padding: '12px', borderRadius: '8px' }}>
                      <div style={{ fontSize: '20px', fontWeight: 'bold' }}>{sessionDetail.clusters?.length || 0}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Thematic Clusters</div>
                    </div>
                  </div>

                  {sessionDetail.final_output && sessionDetail.final_output.deliberation_metadata && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                        <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Duration:</span>
                        <span style={{ fontSize: '13px', fontWeight: '600' }}>
                          {sessionDetail.final_output.deliberation_metadata.duration_ms ? `${(sessionDetail.final_output.deliberation_metadata.duration_ms / 1000).toFixed(2)}s` : 'N/A'}
                        </span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                        <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Active Experts:</span>
                        <span style={{ fontSize: '13px', fontWeight: '600' }}>
                          {sessionDetail.final_output.deliberation_metadata.total_agents_involved || 4}
                        </span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                        <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Refinement Loops:</span>
                        <span style={{ fontSize: '13px', fontWeight: '600' }}>
                          {sessionDetail.final_output.deliberation_metadata.total_iterations || 1}
                        </span>
                      </div>
                    </div>
                  )}

                  <div style={{ border: '1px dashed var(--border-subtle)', padding: '12px', borderRadius: '8px', fontSize: '12px', color: 'var(--text-secondary)', background: 'white' }}>
                    💡 Klik kartu ide di kanvas sebelah kiri untuk membuka detail logic arsitektur, kelebihan, kekurangan, dan risiko.
                  </div>
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)', fontSize: '13px' }}>
                  Tidak ada sesi aktif. Mulai sesi baru untuk memantau metadata.
                </div>
              )}
            </div>
          )}
        </aside>

      </div>

      {/* Dynamic Agent Settings Overlay / Modal */}
      {showSettings && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex',
          alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div style={{
            background: 'white', borderRadius: 'var(--radius-lg)', width: '100%',
            maxWidth: '860px', maxHeight: '90vh', display: 'flex', flexDirection: 'column',
            overflow: 'hidden', boxShadow: 'var(--shadow-soft)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid var(--border-subtle)' }}>
              <h3 style={{ fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Users size={20} /> Konfigurasi Dewan Pakar (18+ Agents Registry)
              </h3>
              <button 
                style={{ background: 'transparent', border: 'none', cursor: 'pointer' }}
                onClick={() => setShowSettings(false)}
              >
                <X size={20} />
              </button>
            </div>
            
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <p style={{ fontSize: '13.5px', color: 'var(--text-secondary)', margin: 0 }}>
                Pilih agen dewan pakar yang ingin Anda libatkan dalam deliberasi dan atur model / LLM provider individual mereka.
              </p>
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {allAgents.map(agent => (
                  <div 
                    key={agent.agent_id}
                    style={{
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '8px',
                      padding: '12px 16px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      background: agent.enabled ? 'white' : '#f8f9fa',
                      opacity: agent.enabled ? 1 : 0.8
                    }}
                  >
                    <div style={{ flex: 1, paddingRight: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <input 
                          type="checkbox"
                          checked={agent.enabled}
                          onChange={(e) => updateAgentConfig(agent.agent_id, { enabled: e.target.checked })}
                          style={{ cursor: 'pointer' }}
                        />
                        <strong style={{ fontSize: '14px' }}>{agent.name}</strong>
                        <span style={{ fontSize: '11px', background: '#eef2f6', padding: '2px 6px', borderRadius: '4px', color: 'var(--text-secondary)' }}>
                          {agent.role}
                        </span>
                      </div>
                      <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                        {agent.objective}
                      </div>
                    </div>
                    
                    {agent.enabled && (
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        {/* Provider Selection */}
                        <select 
                          value={agent.provider} 
                          onChange={(e) => updateAgentConfig(agent.agent_id, { provider: e.target.value })}
                          style={{ padding: '6px', fontSize: '12px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }}
                        >
                          <option value="openai">OpenAI</option>
                          <option value="gemini">Gemini</option>
                          <option value="lm_studio">LM Studio</option>
                          <option value="ollama">Ollama</option>
                        </select>

                        {/* Model identifier */}
                        <input 
                          type="text" 
                          value={agent.model}
                          onChange={(e) => updateAgentConfig(agent.agent_id, { model: e.target.value })}
                          style={{ padding: '6px', fontSize: '12px', width: '120px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }}
                          placeholder="Model Name"
                        />

                        {/* Temperature */}
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Temp:</span>
                          <input 
                            type="number" 
                            step="0.1" 
                            min="0" 
                            max="2"
                            value={agent.temperature}
                            onChange={(e) => updateAgentConfig(agent.agent_id, { temperature: parseFloat(e.target.value) })}
                            style={{ padding: '6px', fontSize: '12px', width: '50px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div style={{ padding: '16px 24px', borderTop: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'flex-end', background: '#faf9f6' }}>
              <button 
                className="start-btn" 
                onClick={() => setShowSettings(false)}
              >
                Close Settings
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
