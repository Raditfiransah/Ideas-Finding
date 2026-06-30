import React, { useState, useEffect, useRef } from 'react';
import { 
  Play, Pause, Compass, Layers, AlertTriangle, CheckCircle, 
  HelpCircle, Cpu, FileText, ChevronRight, X, Clock, Database,
  ArrowRight, Sparkles, Sliders, BarChart2, Plus, MessageSquare,
  Settings, Users, ShieldAlert, Award, Grid, RefreshCw,
  FolderGit2, History, Terminal, Wifi, WifiOff, Search, Info,
  ExternalLink, Network, TrendingUp, GitBranch
} from 'lucide-react';

// Stage views
import ProblemUnderstanding from './components/stages/ProblemUnderstanding';
import TaskDecomposition from './components/stages/TaskDecomposition';
import IdeaGeneration from './components/stages/IdeaGeneration';
import ClusteringView from './components/stages/ClusteringView';
import FusionView from './components/stages/FusionView';
import CrossDiscussion from './components/stages/CrossDiscussion';
import JudgeView from './components/stages/JudgeView';
import FinalOutputView from './components/stages/FinalOutputView';

// Visualizations
import ConfidenceTimeline from './components/visualizations/ConfidenceTimeline';
import TreeOfThought from './components/visualizations/TreeOfThought';
import MindmapView from './components/visualizations/MindmapView';
import WorkflowDAG from './components/visualizations/WorkflowDAG';

// Metrics
import MemoryMetrics from './components/MemoryMetrics';

const API_BASE = 'http://localhost:8000/api/v1';
const WS_BASE = 'ws://localhost:8000/ws';

const STAGES = [
  { id: 'understanding', label: 'Problem Understanding', tab: 'stage' },
  { id: 'planning', label: 'Task Planning', tab: 'stage' },
  { id: 'ideas', label: 'Idea Generation', tab: 'stage' },
  { id: 'clustering', label: 'Clustering & Rank', tab: 'stage' },
  { id: 'fusion', label: 'Idea Fusion', tab: 'stage' },
  { id: 'discussion', label: 'Cross Discussion', tab: 'stage' },
  { id: 'judge', label: 'Judge Evaluation', tab: 'stage' },
  { id: 'final_output', label: 'Final Decision', tab: 'executive' },
];

const STAGE_STATUS_MAP = {
  'understanding': 0, 'planning': 1, 'generating': 2,
  'normalizing': 3, 'deduplicating': 3, 'clustering': 3, 'ranking': 3,
  'reviewing': 4, 'reflecting': 4, 'fusing': 4, 'consensus': 5,
  'discussion': 5, 'judging': 6,
};

export default function App() {
  const [viewMode, setViewMode] = useState('executive');
  const [prompt, setPrompt] = useState('');
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sessionDetail, setSessionDetail] = useState(null);
  const [selectedIdea, setSelectedIdea] = useState(null);
  const [modalIdea, setModalIdea] = useState(null);
  const [activeTab, setActiveTab] = useState('ideas');
  const [activeStage, setActiveStage] = useState('understanding');
  const [vizTab, setVizTab] = useState('stage');

  // Projects
  const [projects, setProjects] = useState(() => {
    try { return JSON.parse(localStorage.getItem('ade_projects')) || ['Default Project']; }
    catch { return ['Default Project']; }
  });
  const [activeProject, setActiveProject] = useState(() => {
    try { return localStorage.getItem('ade_active_project') || 'Default Project'; }
    catch { return 'Default Project'; }
  });
  const [showProjectInput, setShowProjectInput] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');

  // Timeline & filters
  const [timelineEvents, setTimelineEvents] = useState([]);
  const [expandedClusters, setExpandedClusters] = useState({});
  const [ideaFilter, setIdeaFilter] = useState('all');

  // Agent settings
  const [showSettings, setShowSettings] = useState(false);
  const [allAgents, setAllAgents] = useState([]);

  // Agent real-time status
  const [agentStatuses, setAgentStatuses] = useState({
    analyst: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    engineer: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    researcher: { status: 'waiting', progress: 0, message: 'Menunggu...' },
    critic: { status: 'waiting', progress: 0, message: 'Menunggu...' }
  });

  // Connection & logs
  const [backendStatus, setBackendStatus] = useState('checking');
  const [wsConnected, setWsConnected] = useState(false);
  const [logs, setLogs] = useState([]);
  const [showLogs, setShowLogs] = useState(false);
  const [progressPercent, setProgressPercent] = useState(0);
  const logsEndRef = useRef(null);
  const wsRef = useRef(null);

  // Auto-scroll logs
  useEffect(() => {
    if (showLogs && logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs, showLogs]);

  // Health check
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE}/health/ready`);
        setBackendStatus(res.ok ? 'connected' : 'disconnected');
      } catch { setBackendStatus('disconnected'); }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  // Persist projects
  useEffect(() => { localStorage.setItem('ade_projects', JSON.stringify(projects)); }, [projects]);
  useEffect(() => { localStorage.setItem('ade_active_project', activeProject); }, [activeProject]);

  // Fetch initial data
  useEffect(() => { fetchSessions(); fetchAgents(); }, []);

  // Poll timeline
  useEffect(() => {
    if (activeSessionId && activeTab === 'timeline') fetchTimeline(activeSessionId);
  }, [activeSessionId, activeTab]);

  // Progress bar
  useEffect(() => {
    if (!sessionDetail) { setProgressPercent(0); return; }
    if (sessionDetail.status === 'completed') { setProgressPercent(100); return; }
    const stageIdx = STAGE_STATUS_MAP[sessionDetail.current_stage];
    setProgressPercent(stageIdx !== undefined ? Math.round((stageIdx / (STAGES.length - 1)) * 100) : 0);
  }, [sessionDetail]);

  const addLog = (type, source, message) => {
    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    setLogs(prev => [...prev.slice(-99), { time, type, source, message }]);
  };

  // Projects
  const handleCreateProject = () => {
    const name = newProjectName.trim();
    if (!name || projects.includes(name)) return;
    setProjects(prev => [...prev, name]);
    setActiveProject(name);
    setNewProjectName('');
    setShowProjectInput(false);
    addLog('success', 'system', `Project "${name}" created`);
  };
  const handleDeleteProject = (name) => {
    if (projects.length <= 1) return;
    setProjects(prev => prev.filter(p => p !== name));
    if (activeProject === name) setActiveProject(projects.find(p => p !== name));
  };
  const handleInspectSession = async (sessionId) => {
    await loadSession(sessionId);
    setViewMode('expert');
    setActiveTab('ideas');
    setVizTab('stage');
  };

  // API helpers
  const fetchSessions = async () => {
    try {
      const res = await fetch(`${API_BASE}/sessions`);
      if (res.ok) setSessions(await res.json());
    } catch (e) { console.error('Failed to fetch sessions:', e); }
  };
  const fetchAgents = async () => {
    try {
      const res = await fetch(`${API_BASE}/agents`);
      if (res.ok) setAllAgents(await res.json());
    } catch (e) { console.error('Failed to fetch agents:', e); }
  };
  const fetchTimeline = async (sessionId) => {
    try {
      const res = await fetch(`${API_BASE}/history/timeline/${sessionId}`);
      if (res.ok) setTimelineEvents(await res.json());
    } catch (e) { console.error('Failed to fetch timeline:', e); }
  };
  const updateAgentConfig = async (agentId, updates) => {
    try {
      const res = await fetch(`${API_BASE}/agents/${agentId}`, {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(updates)
      });
      if (res.ok) fetchAgents();
    } catch (e) { console.error('Failed to update agent config:', e); }
  };

  // Session & WebSocket
  const loadSession = async (sessionId) => {
    try {
      if (wsRef.current) wsRef.current.close();
      const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
      if (res.ok) {
        const data = await res.json();
        setSessionDetail(data);
        setActiveSessionId(sessionId);
        setSelectedIdea(null);
        setTimelineEvents([]);
        fetchTimeline(sessionId);
        if (data.status === 'completed') {
          setAgentStatuses({
            analyst: { status: 'done', progress: 1, message: 'Selesai.' },
            engineer: { status: 'done', progress: 1, message: 'Selesai.' },
            researcher: { status: 'done', progress: 1, message: 'Selesai.' },
            critic: { status: 'done', progress: 1, message: 'Selesai.' }
          });
          addLog('success', 'system', `Session completed with ${data.ideas?.length || 0} ideas`);
        } else if (data.status === 'running') {
          connectWebSocket(sessionId);
          addLog('info', 'system', 'Resumed watching running session');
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
      addLog('error', 'system', `Failed to load session: ${e.message}`);
    }
  };

  const connectWebSocket = (sessionId) => {
    const clientId = `client_${Math.random().toString(36).substring(7)}`;
    const ws = new WebSocket(`${WS_BASE}/${sessionId}/${clientId}`);
    wsRef.current = ws;

    ws.onopen = () => { setWsConnected(true); addLog('info', 'system', 'WebSocket connected'); };
    ws.onclose = () => { setWsConnected(false); addLog('warning', 'system', 'WebSocket disconnected'); };
    ws.onerror = () => { setWsConnected(false); addLog('error', 'system', 'WebSocket error'); };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === 'stage.started') {
        addLog('info', 'pipeline', `Stage started: ${msg.stage}`);
        const stageConfig = STAGES.find(s => s.id === msg.stage);
        if (stageConfig) setActiveStage(msg.stage);
      } else if (msg.type === 'stage.completed') {
        addLog('success', 'pipeline', `Stage completed: ${msg.stage}`);
      }
      if (msg.type === 'stage.started') {
        setSessionDetail(prev => ({ ...prev, status: 'running', current_stage: msg.stage }));
      } else if (msg.type === 'agent.status_changed') {
        addLog('agent', msg.agent_id, msg.message || `Status: ${msg.status}`);
        setAgentStatuses(prev => ({ ...prev, [msg.agent_id]: { status: msg.status, progress: msg.progress, message: msg.message || 'Thinking...' } }));
      } else if (msg.type === 'agent.idea_generated') {
        addLog('agent', msg.agent_id, `Generated idea: ${msg.idea.title}`);
        setSessionDetail(prev => {
          if (!prev) return prev;
          if (prev.ideas.some(i => i.id === msg.idea.id)) return prev;
          return { ...prev, ideas: [...prev.ideas, { id: msg.idea.id, agent_type: msg.agent_id.charAt(0).toUpperCase() + msg.agent_id.slice(1), title: msg.idea.title, summary: msg.idea.summary, confidence: msg.idea.confidence, advantages: [], disadvantages: [], risks: [], assumptions: [], required_resources: [], references: [] }] };
        });
      } else if (msg.type === 'stage.completed') {
        loadSession(sessionId);
      } else if (msg.type === 'session.completed') {
        addLog('success', 'system', 'Session completed!');
        setSessionDetail(prev => ({ ...prev, status: 'completed', final_output: msg.data }));
        setAgentStatuses({ analyst: { status: 'done', progress: 1, message: 'Selesai.' }, engineer: { status: 'done', progress: 1, message: 'Selesai.' }, researcher: { status: 'done', progress: 1, message: 'Selesai.' }, critic: { status: 'done', progress: 1, message: 'Selesai.' } });
        fetchSessions();
      }
    };
  };

  const handleStartDeliberation = async () => {
    if (!prompt.trim()) return;
    try {
      const resSession = await fetch(`${API_BASE}/sessions`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_prompt: prompt, project: activeProject })
      });
      if (!resSession.ok) throw new Error('Failed to create session');
      const session = await resSession.json();
      setSessions(prev => [session, ...prev]);
      setActiveSessionId(session.id);
      setSessionDetail({ id: session.id, user_prompt: prompt, status: 'running', ideas: [], clusters: [], final_output: null });
      setSelectedIdea(null);
      setPrompt('');
      addLog('info', 'system', `Session started: "${prompt.substring(0, 50)}..."`);
      connectWebSocket(session.id);
      await fetch(`${API_BASE}/sessions/${session.id}/start`, { method: 'POST' });
    } catch (e) { console.error('Error starting deliberation:', e); addLog('error', 'system', `Error: ${e.message}`); }
  };

  const toggleCluster = (id) => setExpandedClusters(prev => ({ ...prev, [id]: !prev[id] }));
  const handleStageClick = (stage) => {
    if (stage.tab === 'executive') { setViewMode('executive'); return; }
    if (stage.tab === 'stage') { setViewMode('expert'); setVizTab('stage'); setActiveStage(stage.id); return; }
    setViewMode('expert'); setVizTab(stage.tab); setActiveStage(stage.id);
  };
  const currentStageIdx = sessionDetail ? STAGES.findIndex(s => s.id === (sessionDetail.current_stage || 'understanding')) : -1;
  const projectSessions = sessions.filter(s => s.project === activeProject || !activeProject || activeProject === 'Default Project');

  // Render stage-specific workspace content
  const renderStageContent = () => {
    switch (activeStage) {
      case 'understanding': return <ProblemUnderstanding sessionDetail={sessionDetail} />;
      case 'planning': return <TaskDecomposition sessionDetail={sessionDetail} />;
      case 'ideas': return <IdeaGeneration sessionDetail={sessionDetail} agentStatuses={agentStatuses} onSelectIdea={(idea) => { setSelectedIdea(idea); setModalIdea(idea); }} />;
      case 'clustering': return <ClusteringView sessionDetail={sessionDetail} onSelectIdea={(idea) => { setSelectedIdea(idea); setModalIdea(idea); }} />;
      case 'fusion': return <FusionView sessionDetail={sessionDetail} />;
      case 'discussion': return <CrossDiscussion sessionDetail={sessionDetail} timelineEvents={timelineEvents} />;
      case 'judge': return <JudgeView sessionDetail={sessionDetail} />;
      case 'final_output': return <FinalOutputView sessionDetail={sessionDetail} />;
      default: return <div className="stage-empty"><p>Select a stage to view details.</p></div>;
    }
  };

  return (
    <div className="app-container">
      {/* HEADER */}
      <header className="app-header">
        <div className="logo-section">
          <div className="logo-badge">Δ</div>
          <div className="logo-text">AI Deliberation Studio</div>
          <div className="connection-indicators">
            <span className={`conn-indicator ${backendStatus}`} title={`Backend: ${backendStatus}`}>
              {backendStatus === 'connected' ? <Wifi size={12} /> : backendStatus === 'checking' ? <Clock size={12} /> : <WifiOff size={12} />}
            </span>
            <span className={`conn-indicator ${wsConnected ? 'connected' : 'disconnected'}`} title={`WS: ${wsConnected ? 'Connected' : 'Disconnected'}`}>
              {wsConnected ? <Wifi size={12} /> : <WifiOff size={12} />}
            </span>
          </div>
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Visualization tabs (only in expert mode) */}
          {sessionDetail && viewMode === 'expert' && (
            <div className="viz-tabs">
              <button className={`viz-tab ${vizTab === 'stage' ? 'active' : ''}`} onClick={() => setVizTab('stage')}>
                <Layers size={14} /> Stages
              </button>
              <button className={`viz-tab ${vizTab === 'graph' ? 'active' : ''}`} onClick={() => setVizTab('graph')}>
                <Network size={14} /> DAG
              </button>
              <button className={`viz-tab ${vizTab === 'timeline' ? 'active' : ''}`} onClick={() => setVizTab('timeline')}>
                <TrendingUp size={14} /> Timeline
              </button>
              <button className={`viz-tab ${vizTab === 'tree' ? 'active' : ''}`} onClick={() => setVizTab('tree')}>
                <GitBranch size={14} /> Tree
              </button>
              <button className={`viz-tab ${vizTab === 'mindmap' ? 'active' : ''}`} onClick={() => setVizTab('mindmap')}>
                <Compass size={14} /> Mindmap
              </button>
            </div>
          )}

          <button className="toggle-btn" style={{ display: 'flex', alignItems: 'center', gap: '6px', border: '1px solid var(--border-subtle)' }} onClick={() => setShowLogs(!showLogs)}>
            <Terminal size={15} /> Logs {logs.length > 0 && <span className="log-badge">{logs.length}</span>}
          </button>

          {sessionDetail && (
            <div className="mode-toggle">
              <button className={`toggle-btn ${viewMode === 'executive' ? 'active' : ''}`} onClick={() => setViewMode('executive')}>Executive Mode</button>
              <button className={`toggle-btn ${viewMode === 'expert' ? 'active' : ''}`} onClick={() => setViewMode('expert')}>Deliberation Studio</button>
            </div>
          )}
          
          <button className="toggle-btn" style={{ display: 'flex', alignItems: 'center', gap: '6px', border: '1px solid var(--border-subtle)' }} onClick={() => setShowSettings(true)}>
            <Settings size={15} /> Configure Panel ({allAgents.filter(a => a.enabled).length})
          </button>
        </div>
      </header>

      {/* LOG CONSOLE */}
      {showLogs && (
        <div className="log-console">
          <div className="log-header">
            <span><Terminal size={14} /> Event Log</span>
            <button className="close-btn" onClick={() => setShowLogs(false)}><X size={14} /></button>
          </div>
          <div className="log-body">
            {logs.length === 0 && <div className="log-empty">No events yet.</div>}
            {logs.map((log, i) => (
              <div key={i} className={`log-entry log-${log.type}`}>
                <span className="log-time">{log.time}</span>
                <span className="log-source">{log.source}</span>
                <span className="log-msg">{log.message}</span>
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>
        </div>
      )}

      {/* MAIN WORKSPACE */}
      <div className="main-workspace">
        
        {/* LEFT SIDEBAR */}
        <aside className="left-sidebar">
          <div className="projects-section">
            <div className="sidebar-title" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span><FolderGit2 size={14} /> Projects</span>
              <button className="icon-btn" onClick={() => setShowProjectInput(!showProjectInput)} title="New Project"><Plus size={14} /></button>
            </div>
            {showProjectInput && (
              <div className="project-input-row">
                <input type="text" value={newProjectName} onChange={(e) => setNewProjectName(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && handleCreateProject()} placeholder="Project name..." autoFocus />
                <button className="start-btn" style={{ padding: '4px 10px', fontSize: '11px' }} onClick={handleCreateProject}>Add</button>
              </div>
            )}
            <div className="project-list">
              {projects.map(p => (
                <div key={p} className={`project-item ${activeProject === p ? 'active' : ''}`} onClick={() => setActiveProject(p)}>
                  <span className="project-name">{p}</span>
                  {projects.length > 1 && <button className="icon-btn" style={{ opacity: 0.5 }} onClick={(e) => { e.stopPropagation(); handleDeleteProject(p); }} title="Delete"><X size={12} /></button>}
                </div>
              ))}
            </div>
          </div>

          <div>
            <button className="start-btn" style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }} onClick={() => { setActiveSessionId(null); setSessionDetail(null); setSelectedIdea(null); }}>
              <Plus size={16} /> New Session
            </button>
          </div>
          
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div className="sidebar-title">Riwayat Rapat</div>
            {projectSessions.map(s => (
              <div key={s.id} className={`session-item ${activeSessionId === s.id ? 'active' : ''}`}>
                <div className="session-title-row">
                  <div className="session-title" onClick={() => loadSession(s.id)}>{s.user_prompt}</div>
                  <button className="inspect-btn" title="Open in Studio View" onClick={(e) => { e.stopPropagation(); handleInspectSession(s.id); }}><ExternalLink size={12} /></button>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '4px' }}>
                  <span className="session-status-badge">{s.status}</span>
                  <span className="session-status-badge" style={{ fontSize: '10px' }}>{new Date(s.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        </aside>

        {/* MIDDLE CANVAS */}
        <main className="workspace-canvas">
          
          {/* Pipeline Navigator */}
          {sessionDetail && (
            <div className="pipeline-navigator">
              {STAGES.map((stage, idx) => {
                const isCompleted = currentStageIdx >= idx;
                const isActive = currentStageIdx === idx;
                return (
                  <React.Fragment key={stage.id}>
                    <div className={`pipeline-step ${isCompleted ? 'completed' : ''} ${isActive ? 'active' : ''}`} onClick={() => handleStageClick(stage)} title={stage.label}>
                      <div className="step-indicator">{isCompleted && !isActive ? '✓' : idx + 1}</div>
                      <span>{stage.label}</span>
                    </div>
                    {idx < STAGES.length - 1 && <ChevronRight size={12} className="step-arrow" />}
                  </React.Fragment>
                );
              })}
            </div>
          )}

          {/* Progress bar */}
          {sessionDetail && sessionDetail.status !== 'completed' && progressPercent > 0 && (
            <div className="global-progress-bar">
              <div className="global-progress-fill" style={{ width: `${progressPercent}%` }}></div>
              <span className="global-progress-text">{progressPercent}%</span>
            </div>
          )}

          {/* Running state - Agents dashboard */}
          {sessionDetail && sessionDetail.status === 'running' && vizTab === 'stage' && activeStage === 'ideas' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontFamily: 'var(--font-heading)' }}>Proses Diskusi Dewan Pakar</h3>
              <div className="agents-grid">
                {Object.entries(agentStatuses).map(([agentId, data]) => (
                  <div key={agentId} className="agent-card">
                    <div className="agent-header">
                      <div className="agent-info">
                        <div className="agent-avatar">{agentId.charAt(0).toUpperCase()}</div>
                        <div className="agent-name" style={{ textTransform: 'capitalize' }}>{agentId} Agent</div>
                      </div>
                      <span className={`agent-badge ${data.status}`}>{data.status}</span>
                    </div>
                    <div className="agent-progress-bar"><div className="agent-progress-fill" style={{ width: `${data.progress * 100}%` }}></div></div>
                    <div className="agent-message">{data.message}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Main Content */}
          {!sessionDetail ? (
            // Prompt intake
            <div className="prompt-box-card" style={{ maxWidth: '720px', margin: '60px auto 0' }}>
              <div className="prompt-title-section">
                <h2 style={{ fontSize: '24px', fontFamily: 'var(--font-heading)' }}>Mulai Rapat Dewan Pakar AI</h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14.5px', fontFamily: 'var(--font-body)' }}>
                  Jelaskan masalah kompleks yang sedang Anda hadapi. Panel agent kami akan melakukan investigasi, 
                  berdebat, merancang beberapa ide solusi independen, lalu menyatukannya menjadi rekomendasi keputusan final.
                </p>
              </div>
              <div className="input-container">
                <textarea placeholder="Ketik masalah Anda di sini..." value={prompt} onChange={(e) => setPrompt(e.target.value)} />
                <button className="start-btn" onClick={handleStartDeliberation}>Jalankan Sesi</button>
              </div>
              <div style={{ marginTop: '12px' }}>
                <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-secondary)' }}>CONTOH TOPIK DISKUSI:</span>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '6px' }}>
                  {["Bagaimana merancang sistem rekomendasi game yang akurat?", "Membangun arsitektur deteksi fraud transaksi real-time", "Strategi migrasi cloud database dengan zero-downtime"].map((ex, idx) => (
                    <button key={idx} style={{ border: '1px solid var(--border-subtle)', background: 'white', padding: '6px 12px', borderRadius: 'var(--radius-full)', fontSize: '12px', cursor: 'pointer', color: 'var(--text-primary)' }} onClick={() => setPrompt(ex)}>{ex}</button>
                  ))}
                </div>
              </div>
            </div>
          ) : viewMode === 'executive' ? (
            // EXECUTIVE VIEW
            sessionDetail.final_output ? (
              <div className="executive-view-container">
                <div className="summary-card">
                  <div className="summary-card-header">
                    <span style={{ color: 'var(--color-accent-orange)', fontSize: '12px', fontWeight: 'bold', textTransform: 'uppercase' }}>Keputusan Final Dewan Pakar (Confidence {Math.round(sessionDetail.final_output.confidence * 100)}%)</span>
                    <h2 className="solution-title">{sessionDetail.final_output.selected_solution?.title}</h2>
                  </div>
                  <div className="summary-divider"></div>
                  <div><h4 style={{ marginBottom: '6px' }}>Ringkasan Eksekutif</h4><p style={{ fontFamily: 'var(--font-body)', fontSize: '16px', color: '#333' }}>{sessionDetail.final_output.executive_summary}</p></div>
                  <div style={{ marginTop: '20px' }}><h4 style={{ marginBottom: '6px' }}>Alasan Keputusan Utama</h4><p style={{ fontFamily: 'var(--font-body)', fontSize: '15px', color: '#555' }}>{sessionDetail.final_output.reason}</p></div>
                  <div className="summary-divider"></div>
                  <div className="section-grid-2">
                    <div>
                      <h4 style={{ marginBottom: '12px' }}>Rencana Implementasi Phased</h4>
                      {sessionDetail.final_output.implementation_plan?.map(p => (
                        <div key={p.phase} className="plan-phase-card"><span className="phase-number">{p.phase} (Target: {p.timeline})</span><ul style={{ paddingLeft: '16px', fontSize: '13px', marginTop: '4px' }}>{p.deliverables?.map((t, idx) => <li key={idx}>{t}</li>)}</ul></div>
                      ))}
                    </div>
                    <div>
                      <h4 style={{ marginBottom: '12px' }}>Mitigasi Risiko Utama</h4>
                      {sessionDetail.final_output.potential_risks?.map((r, idx) => (
                        <div key={idx} className="risk-item-row">
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}><span style={{ fontWeight: '600', fontSize: '13.5px' }}>{r.risk}</span><span className="risk-severity-badge" style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '11px', background: r.severity?.toLowerCase() === 'high' ? '#fee2e2' : '#fef3c7', color: r.severity?.toLowerCase() === 'high' ? '#991b1b' : '#92400e' }}>{r.severity}</span></div>
                          <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}><b>Mitigasi:</b> {r.mitigation}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
                {sessionDetail.final_output.alternative_solutions?.length > 0 && (
                  <div className="summary-card"><h4>Alternatif yang Dievaluasi</h4>{sessionDetail.final_output.alternative_solutions.map((a, i) => <div key={i} style={{ padding: '8px 0', borderBottom: '1px solid var(--border-subtle)' }}><strong>{a.title || a}</strong> — {a.reason_not_selected || ''}</div>)}</div>
                )}
              </div>
            ) : (
              <div className="summary-card" style={{ textAlign: 'center', padding: '60px' }}>
                <div style={{ fontSize: '24px', color: 'var(--text-secondary)' }}>Menunggu Solusi Final Dirumuskan...</div>
                <p style={{ marginTop: '10px', color: 'var(--text-secondary)', fontSize: '14px' }}>Saat ini dewan pakar sedang melakukan perdebatan, clustering ide, dan perumusan konsensus.</p>
              </div>
            )
          ) : (
            // EXPERT / STUDIO VIEW
            <>
              {/* Visualization content based on vizTab */}
              {vizTab === 'stage' && (
                /* Stage-specific workspace content */
                <div className="stage-workspace">
                  {renderStageContent()}
                </div>
              )}

              {vizTab === 'graph' && (
                <WorkflowDAG sessionDetail={sessionDetail} onStageClick={(stageId) => { setActiveStage(stageId); setVizTab('stage'); }} />
              )}

              {vizTab === 'timeline' && (
                <ConfidenceTimeline sessionDetail={sessionDetail} />
              )}

              {vizTab === 'tree' && (
                <TreeOfThought sessionDetail={sessionDetail} />
              )}

              {vizTab === 'mindmap' && (
                <MindmapView sessionDetail={sessionDetail} />
              )}
            </>
          )}
        </main>

        {/* RIGHT SIDEBAR */}
        <aside className="detail-side-panel">
          {selectedIdea ? (
            <div>
              <div className="panel-header">
                <div>
                  <span className="idea-meta">{selectedIdea.agent_type} Idea</span>
                  <h3 style={{ fontSize: '18px', marginTop: '4px' }}>{selectedIdea.title}</h3>
                </div>
                <button className="close-btn" onClick={() => setSelectedIdea(null)}><X size={18} /></button>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '16px' }}>
                <div><div className="detail-section-title">Confidence Rating</div><div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '4px' }}>{Math.round(selectedIdea.confidence * 100)}%</div></div>
                <div><div className="detail-section-title">Summary</div><p className="detail-text-block" style={{ marginTop: '4px' }}>{selectedIdea.summary}</p></div>
                <div><div className="detail-section-title">Reasoning & logic</div><p className="detail-text-block" style={{ marginTop: '4px' }}>{selectedIdea.reasoning}</p></div>
                {selectedIdea.advantages?.length > 0 && <div><div className="detail-section-title">Kelebihan</div><ul className="detail-list">{selectedIdea.advantages.map((adv, idx) => <li key={idx}>{adv}</li>)}</ul></div>}
                {selectedIdea.disadvantages?.length > 0 && <div><div className="detail-section-title">Kekurangan</div><ul className="detail-list">{selectedIdea.disadvantages.map((dis, idx) => <li key={idx}>{dis}</li>)}</ul></div>}
                {selectedIdea.risks?.length > 0 && (
                  <div><div className="detail-section-title">Risiko Teridentifikasi</div>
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
            <div>
              <div className="panel-header"><h3 style={{ fontSize: '16px' }}>Deliberation Metadata</h3></div>
              {sessionDetail ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', marginTop: '16px' }}>
                  <div style={{ background: '#faf9f6', padding: '16px', borderRadius: '12px', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 'bold' }}>Session ID</div>
                    <div style={{ fontSize: '11px', fontFamily: 'var(--font-mono)', marginTop: '4px', overflowWrap: 'break-word' }}>{sessionDetail.id}</div>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                    <div style={{ background: '#faf9f6', padding: '12px', borderRadius: '8px' }}><div style={{ fontSize: '20px', fontWeight: 'bold' }}>{sessionDetail.ideas?.length || 0}</div><div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Total Ideas Pool</div></div>
                    <div style={{ background: '#faf9f6', padding: '12px', borderRadius: '8px' }}><div style={{ fontSize: '20px', fontWeight: 'bold' }}>{sessionDetail.clusters?.length || 0}</div><div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Thematic Clusters</div></div>
                  </div>
                  {sessionDetail.final_output?.deliberation_metadata && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}><span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Duration:</span><span style={{ fontSize: '13px', fontWeight: '600' }}>{sessionDetail.final_output.deliberation_metadata.duration_ms ? `${(sessionDetail.final_output.deliberation_metadata.duration_ms / 1000).toFixed(2)}s` : 'N/A'}</span></div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}><span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Active Experts:</span><span style={{ fontSize: '13px', fontWeight: '600' }}>{sessionDetail.final_output.deliberation_metadata.total_agents_involved || 4}</span></div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}><span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Refinement Loops:</span><span style={{ fontSize: '13px', fontWeight: '600' }}>{sessionDetail.final_output.deliberation_metadata.total_iterations || 1}</span></div>
                    </div>
                  )}
                  {/* Memory Metrics */}
                  <MemoryMetrics sessionDetail={sessionDetail} />
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)', fontSize: '13px' }}>Tidak ada sesi aktif. Mulai sesi baru untuk memantau metadata.</div>
              )}
            </div>
          )}
        </aside>
      </div>

      {/* IDEA MODAL */}
      {modalIdea && (
        <div className="modal-overlay" onClick={() => setModalIdea(null)}>
          <div className="modal-content idea-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <span style={{ fontSize: '11px', background: '#f5efe6', padding: '2px 8px', borderRadius: '8px', fontWeight: 'bold' }}>{modalIdea.agent_type}</span>
                <h3 style={{ fontSize: '20px', marginTop: '8px' }}>{modalIdea.title}</h3>
              </div>
              <button className="close-btn" onClick={() => setModalIdea(null)}><X size={20} /></button>
            </div>
            <div className="modal-body">
              <div><div className="detail-section-title">Confidence Rating</div><div style={{ fontSize: '28px', fontWeight: 'bold', marginTop: '4px' }}>{Math.round(modalIdea.confidence * 100)}%</div></div>
              <div style={{ marginTop: '16px' }}><div className="detail-section-title">Summary</div><p className="detail-text-block" style={{ marginTop: '4px' }}>{modalIdea.summary}</p></div>
              {modalIdea.reasoning && <div style={{ marginTop: '16px' }}><div className="detail-section-title">Reasoning & logic</div><p className="detail-text-block" style={{ marginTop: '4px' }}>{modalIdea.reasoning}</p></div>}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginTop: '16px' }}>
                {modalIdea.advantages?.length > 0 && <div><div className="detail-section-title">Kelebihan</div><ul className="detail-list">{modalIdea.advantages.map((adv, idx) => <li key={idx}>{adv}</li>)}</ul></div>}
                {modalIdea.disadvantages?.length > 0 && <div><div className="detail-section-title">Kekurangan</div><ul className="detail-list">{modalIdea.disadvantages.map((dis, idx) => <li key={idx}>{dis}</li>)}</ul></div>}
              </div>
              {modalIdea.risks?.length > 0 && <div style={{ marginTop: '16px' }}><div className="detail-section-title">Risiko Teridentifikasi</div>{modalIdea.risks.map((r, idx) => (<div key={idx} style={{ fontSize: '13px', background: 'var(--color-light)', padding: '8px', borderRadius: '4px', marginTop: '6px' }}><div style={{ fontWeight: '600' }}>⚠️ {r.risk || r}</div>{r.mitigation && <div style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>Mitigasi: {r.mitigation}</div>}</div>))}</div>}
            </div>
          </div>
        </div>
      )}

      {/* AGENT SETTINGS MODAL */}
      {showSettings && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
          <div style={{ background: 'white', borderRadius: 'var(--radius-lg)', width: '100%', maxWidth: '860px', maxHeight: '90vh', display: 'flex', flexDirection: 'column', overflow: 'hidden', boxShadow: 'var(--shadow-soft)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid var(--border-subtle)' }}>
              <h3 style={{ fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}><Users size={20} /> Konfigurasi Dewan Pakar (18+ Agents Registry)</h3>
              <button style={{ background: 'transparent', border: 'none', cursor: 'pointer' }} onClick={() => setShowSettings(false)}><X size={20} /></button>
            </div>
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <p style={{ fontSize: '13.5px', color: 'var(--text-secondary)', margin: 0 }}>Pilih agen dewan pakar yang ingin Anda libatkan dalam deliberasi dan atur model / LLM provider individual mereka.</p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {allAgents.map(agent => (
                  <div key={agent.agent_id} style={{ border: '1px solid var(--border-subtle)', borderRadius: '8px', padding: '12px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: agent.enabled ? 'white' : '#f8f9fa', opacity: agent.enabled ? 1 : 0.8 }}>
                    <div style={{ flex: 1, paddingRight: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <input type="checkbox" checked={agent.enabled} onChange={(e) => updateAgentConfig(agent.agent_id, { enabled: e.target.checked })} style={{ cursor: 'pointer' }} />
                        <strong style={{ fontSize: '14px' }}>{agent.name}</strong>
                        <span style={{ fontSize: '11px', background: '#eef2f6', padding: '2px 6px', borderRadius: '4px', color: 'var(--text-secondary)' }}>{agent.role}</span>
                      </div>
                      <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>{agent.objective}</div>
                    </div>
                    {agent.enabled && (
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        <select value={agent.provider} onChange={(e) => updateAgentConfig(agent.agent_id, { provider: e.target.value })} style={{ padding: '6px', fontSize: '12px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }}>
                          <option value="openai">OpenAI</option><option value="gemini">Gemini</option><option value="lm_studio">LM Studio</option><option value="ollama">Ollama</option>
                        </select>
                        <input type="text" value={agent.model} onChange={(e) => updateAgentConfig(agent.agent_id, { model: e.target.value })} style={{ padding: '6px', fontSize: '12px', width: '120px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} placeholder="Model Name" />
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}><span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Temp:</span><input type="number" step="0.1" min="0" max="2" value={agent.temperature} onChange={(e) => updateAgentConfig(agent.agent_id, { temperature: parseFloat(e.target.value) })} style={{ padding: '6px', fontSize: '12px', width: '50px', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} /></div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
            <div style={{ padding: '16px 24px', borderTop: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'flex-end', background: '#faf9f6' }}>
              <button className="start-btn" onClick={() => setShowSettings(false)}>Close Settings</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
