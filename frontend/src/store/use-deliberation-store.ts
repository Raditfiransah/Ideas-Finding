import { create } from 'zustand';

export type StageName =
  | 'understanding'
  | 'planning'
  | 'ideas'
  | 'clustering'
  | 'fusion'
  | 'discussion'
  | 'judge'
  | 'final_output';

export interface ProblemUnderstanding {
  problem: string;
  goal: string;
  constraints: string[];
  unknown_information: string[];
  success_criteria: string[];
}

export interface Subproblem {
  id: string;
  title: string;
  description: string;
  suggested_agents: string[];
}

export interface Idea {
  idea_id: string;
  agent_type: string;
  title: string;
  summary: string;
  reasoning: string;
  advantages: string[];
  disadvantages: string[];
  risks: string[];
  assumptions: string[];
  required_resources: string[];
  confidence: number;
  evidence: string[];
  references: string[];
  category: string;
  status: 'active' | 'merged' | 'reviewed';
}

export interface IdeaCluster {
  cluster_id: string;
  name: string;
  description: string;
  idea_ids: string[];
  average_confidence: number;
  total_support: number;
}

export interface IdeaFusion {
  fusion_id: string;
  title: string;
  description: string;
  source_ideas: string[];
  how_combined: string;
  strengths: string[];
  weaknesses: string[];
  confidence: number;
}

export interface DiscussionPost {
  id: string;
  agent_type: string;
  text: string;
  timestamp: string;
  votes: number;
  replies: Array<{ agent: string; text: string }>;
}

export interface DiscussionRound {
  round: number;
  posts: DiscussionPost[];
}

export interface JudgeCandidate {
  candidate_id: string;
  title: string;
  strengths: string[];
  weaknesses: string[];
  tradeoffs: string[];
  confidence: number;
}

export interface FinalOutput {
  executive_summary: string;
  problem: string;
  selected_solution: {
    title: string;
    description: string;
  };
  reason: string;
  tradeoffs: string[];
  implementation_plan: Array<{
    phase: number;
    title: string;
    tasks: string[];
    estimated_effort: string;
  }>;
  potential_risks: Array<{
    risk: string;
    mitigation: string;
    severity: 'high' | 'medium' | 'low';
  }>;
  confidence: number;
  alternative_solutions: Array<{
    title: string;
    reason_not_selected: string;
  }>;
}

export interface ConfidenceData {
  stage: string;
  confidence: number;
  reason?: string;
}

export interface AgentState {
  agent_id: string;
  name: string;
  enabled: boolean;
  avatar: string;
  objective: string;
  thinking_style: string;
  status: 'idle' | 'thinking' | 'done' | 'reviewing' | 'error';
  progress: number;
  ideasCount: number;
}

export interface LogEntry {
  timestamp: string;
  source: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error' | 'agent';
}

export interface DeliberationState {
  // App view control
  viewMode: 'executive' | 'studio';
  setViewMode: (mode: 'executive' | 'studio') => void;
  activeStage: StageName;
  setActiveStage: (stage: StageName) => void;
  stagesConfig: Array<{ name: StageName; label: string; icon: string }>;

  // Projects & Sessions List (History)
  projects: string[];
  activeProject: string;
  setActiveProject: (project: string) => void;
  historySessions: Array<{
    id: string;
    title: string;
    agentsCount: number;
    ideasCount: number;
    duration: string;
    confidence: number;
    date: string;
  }>;

  // Prompt state
  userPrompt: string;
  setUserPrompt: (prompt: string) => void;

  // Active Session & Simulation
  status: 'idle' | 'understanding' | 'planning' | 'ideas' | 'clustering' | 'fusion' | 'discussion' | 'judge' | 'completed' | 'paused';
  setStatus: (status: DeliberationState['status']) => void;
  progressPercent: number;
  setProgressPercent: (progress: number) => void;
  elapsedTimeMs: number;
  setElapsedTimeMs: (time: number | ((prev: number) => number)) => void;
  speed: number;
  setSpeed: (speed: number) => void;
  isPlaying: boolean;
  setIsPlaying: (playing: boolean) => void;

  // Session stats & metrics
  memoryUsage: {
    session: string;
    knowledgePool: string;
    vectorIndex: string;
  };
  setMemoryUsage: (mem: DeliberationState['memoryUsage']) => void;

  // Deliberation engine structures
  agents: AgentState[];
  setAgents: (agents: AgentState[] | ((prev: AgentState[]) => AgentState[])) => void;
  logs: LogEntry[];
  addLog: (log: Omit<LogEntry, 'timestamp'>) => void;
  clearLogs: () => void;

  problemUnderstanding: ProblemUnderstanding | null;
  setProblemUnderstanding: (problem: ProblemUnderstanding | null) => void;
  subproblems: Subproblem[];
  setSubproblems: (subproblems: Subproblem[]) => void;
  ideas: Idea[];
  setIdeas: (ideas: Idea[] | ((prev: Idea[]) => Idea[])) => void;
  clusters: IdeaCluster[];
  setClusters: (clusters: IdeaCluster[]) => void;
  fusions: IdeaFusion[];
  setFusions: (fusions: IdeaFusion[]) => void;
  discussionRounds: DiscussionRound[];
  setDiscussionRounds: (rounds: DiscussionRound[] | ((prev: DiscussionRound[]) => DiscussionRound[])) => void;
  judgeCandidates: JudgeCandidate[];
  setJudgeCandidates: (candidates: JudgeCandidate[]) => void;
  finalOutput: FinalOutput | null;
  setFinalOutput: (output: FinalOutput | null) => void;

  confidenceHistory: ConfidenceData[];
  setConfidenceHistory: (history: ConfidenceData[] | ((prev: ConfidenceData[]) => ConfidenceData[])) => void;

  // Global Actions
  resetSession: () => void;
  loadHistorySession: (id: string) => void;
}

const defaultAgents: AgentState[] = [
  { agent_id: 'moderator', name: 'Moderator', enabled: true, avatar: '💼', objective: 'Regulate discussions and steer stages', thinking_style: 'facilitative', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'analyst', name: 'Analyst', enabled: true, avatar: '📊', objective: 'Identify patterns, data requirements, and key insights', thinking_style: 'analytical', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'engineer', name: 'Engineer', enabled: true, avatar: '👷', objective: 'Architect technical modules and components', thinking_style: 'practical', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'researcher', name: 'Researcher', enabled: true, avatar: '🧑‍🔬', objective: 'Research SOTA methodologies, benchmarks, and papers', thinking_style: 'academic', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'critic', name: 'Critic', enabled: true, avatar: '🧐', objective: 'Identify logical flaws, oversights, and critique solutions', thinking_style: 'critical', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'security', name: 'Security Expert', enabled: true, avatar: '🛡️', objective: 'Perform threat modeling, audit compliance, and safety checks', thinking_style: 'defensive', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'economist', name: 'Economist', enabled: true, avatar: '💰', objective: 'Budget resources, cloud computing cost, and ROI trade-offs', thinking_style: 'cost-effective', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'creative', name: 'Creative Thinker', enabled: true, avatar: '🎨', objective: 'Propose innovative out-of-the-box system concepts', thinking_style: 'divergent', status: 'idle', progress: 0, ideasCount: 0 },
  { agent_id: 'judge', name: 'Judge', enabled: true, avatar: '⚖️', objective: 'Weigh final consensus candidates and output solution', thinking_style: 'judicious', status: 'idle', progress: 0, ideasCount: 0 },
];

export const useDeliberationStore = create<DeliberationState>((set, get) => ({
  // App view control
  viewMode: 'executive',
  setViewMode: (viewMode) => set({ viewMode }),
  activeStage: 'understanding',
  setActiveStage: (activeStage) => set({ activeStage }),
  stagesConfig: [
    { name: 'understanding', label: 'Problem Understanding', icon: '🔍' },
    { name: 'planning', label: 'Task Decomposition', icon: '📦' },
    { name: 'ideas', label: 'Idea Generation', icon: '💡' },
    { name: 'clustering', label: 'Idea Clustering', icon: '🗂️' },
    { name: 'fusion', label: 'Idea Fusion', icon: '🔗' },
    { name: 'discussion', label: 'Cross Discussion', icon: '💬' },
    { name: 'judge', label: 'Judge Evaluation', icon: '⚖️' },
    { name: 'final_output', label: 'Final Decision', icon: '📋' },
  ],

  // Projects & Sessions List (History)
  projects: ['AI Recommender System', 'Cybersecurity Audit Grid', 'Microservices Deployment', 'E-Commerce Scaling'],
  activeProject: 'AI Recommender System',
  setActiveProject: (activeProject) => set({ activeProject }),
  historySessions: [
    { id: '1', title: 'Secure Hybrid Game Recommender', agentsCount: 9, ideasCount: 34, duration: '4m 23s', confidence: 92, date: 'Today, 10:45 AM' },
    { id: '2', title: 'Zero Trust Network Compliance Audit', agentsCount: 7, ideasCount: 22, duration: '3m 10s', confidence: 88, date: 'Yesterday, 4:15 PM' },
    { id: '3', title: 'Financial API Gateway Routing Model', agentsCount: 8, ideasCount: 27, duration: '5m 02s', confidence: 95, date: '2 days ago' },
  ],

  // Prompt state
  userPrompt: 'Build a game recommendation system that handles cold-starts, guarantees sub-200ms latency, and secures user preferences.',
  setUserPrompt: (userPrompt) => set({ userPrompt }),

  // Active Session & Simulation
  status: 'idle',
  setStatus: (status) => set({ status }),
  progressPercent: 0,
  setProgressPercent: (progressPercent) => set({ progressPercent }),
  elapsedTimeMs: 0,
  setElapsedTimeMs: (time) => set((state) => ({
    elapsedTimeMs: typeof time === 'function' ? time(state.elapsedTimeMs) : time
  })),
  speed: 1,
  setSpeed: (speed) => set({ speed }),
  isPlaying: false,
  setIsPlaying: (isPlaying) => set({ isPlaying }),

  // Session stats & metrics
  memoryUsage: {
    session: '0 KB',
    knowledgePool: '0 KB',
    vectorIndex: '0 KB',
  },
  setMemoryUsage: (memoryUsage) => set({ memoryUsage }),

  // Deliberation engine structures
  agents: defaultAgents,
  setAgents: (agents) => set((state) => ({
    agents: typeof agents === 'function' ? agents(state.agents) : agents
  })),
  logs: [],
  addLog: (log) => set((state) => {
    const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    return {
      logs: [...state.logs, { ...log, timestamp: timeStr }].slice(-100), // Cap at 100 logs
    };
  }),
  clearLogs: () => set({ logs: [] }),

  problemUnderstanding: null,
  setProblemUnderstanding: (problemUnderstanding) => set({ problemUnderstanding }),
  subproblems: [],
  setSubproblems: (subproblems) => set({ subproblems }),
  ideas: [],
  setIdeas: (ideas) => set((state) => ({
    ideas: typeof ideas === 'function' ? ideas(state.ideas) : ideas
  })),
  clusters: [],
  setClusters: (clusters) => set({ clusters }),
  fusions: [],
  setFusions: (fusions) => set({ fusions }),
  discussionRounds: [],
  setDiscussionRounds: (rounds) => set((state) => ({
    discussionRounds: typeof rounds === 'function' ? rounds(state.discussionRounds) : rounds
  })),
  judgeCandidates: [],
  setJudgeCandidates: (judgeCandidates) => set({ judgeCandidates }),
  finalOutput: null,
  setFinalOutput: (finalOutput) => set({ finalOutput }),

  confidenceHistory: [],
  setConfidenceHistory: (history) => set((state) => ({
    confidenceHistory: typeof history === 'function' ? history(state.confidenceHistory) : history
  })),

  // Global Actions
  resetSession: () => set({
    status: 'idle',
    progressPercent: 0,
    elapsedTimeMs: 0,
    isPlaying: false,
    problemUnderstanding: null,
    subproblems: [],
    ideas: [],
    clusters: [],
    fusions: [],
    discussionRounds: [],
    judgeCandidates: [],
    finalOutput: null,
    confidenceHistory: [],
    logs: [],
    agents: defaultAgents.map(a => ({ ...a, status: 'idle', progress: 0, ideasCount: 0 })),
    memoryUsage: { session: '0 KB', knowledgePool: '0 KB', vectorIndex: '0 KB' },
  }),

  loadHistorySession: (id) => {
    const session = get().historySessions.find(s => s.id === id);
    if (!session) return;

    // Load full detailed static mock representation corresponding to selected session
    const mockProblem = {
      problem: `Design architecture for ${session.title}`,
      goal: 'Achieve production scale, minimize latency, and satisfy all security constraints.',
      constraints: ['Timeline: 6 weeks', 'Compliance: GDPR/SOC2', 'Budget: Max $10k/month operational cost'],
      unknown_information: ['Source data frequency', 'User density distribution'],
      success_criteria: ['System latency < 250ms', 'Accuracy metric > 90%', 'Scales to 5M active objects'],
    };

    const mockSubproblems = [
      { id: 'sub_1', title: 'Data Feed Layer', description: 'Pipeline processing raw source metrics', suggested_agents: ['Analyst', 'Data Scientist'] },
      { id: 'sub_2', title: 'Core Scoring Engine', description: 'Predictive algorithm executing evaluation scores', suggested_agents: ['Engineer', 'Researcher', 'ML Engineer'] },
      { id: 'sub_3', title: 'Security & Auth Wrapper', description: 'OAuth controls and feature flags encapsulation', suggested_agents: ['Security Expert', 'Legal Advisor'] },
      { id: 'sub_4', title: 'DevOps Grid Infrastructure', description: 'Docker scaling orchestrations', suggested_agents: ['DevOps Engineer', 'Economist'] },
    ];

    const mockIdeas: Idea[] = [
      {
        idea_id: 'analyst_001',
        agent_type: 'Analyst',
        title: 'Real-time Stream Filtering',
        summary: 'Process incoming data feeds in real-time via Apache Kafka',
        reasoning: 'Reduces latency by parsing inputs at ingestion level.',
        advantages: ['Very low latency', 'Scales horizontally'],
        disadvantages: ['Higher setup complexity', 'Message order challenges'],
        risks: ['Data buffer overflow during spike loads'],
        assumptions: ['Kafka brokers have sufficient memory allocations'],
        required_resources: ['3-node Kafka cluster', 'Zookeeper instances'],
        confidence: 0.89,
        evidence: ['Benchmarked 150k events/sec capacity'],
        references: ['Kafka Ingestion Best Practices (2024)'],
        category: 'Data Feed',
        status: 'active',
      },
      {
        idea_id: 'engineer_001',
        agent_type: 'Engineer',
        title: 'Distributed Redis Scoring Cache',
        summary: 'Cache algorithm scoring values using key-value hashes in Redis Cluster',
        reasoning: '90% of scoring calls target repeat entities; caching reduces compute load.',
        advantages: ['Sub-10ms response time', 'Unlocks compute core capacity'],
        disadvantages: ['Memory cost overhead', 'Cache invalidation logic required'],
        risks: ['Stale ratings served if invalidation triggers fail'],
        assumptions: ['Cache hit ratio exceeds 70%'],
        required_resources: ['Redis Cluster instances', 'Cache invalidator service'],
        confidence: 0.94,
        evidence: ['Redis caching reduces overall database requests by 82%'],
        references: ['High-Performance Distributed Databases (Burke, 2021)'],
        category: 'Scoring Engine',
        status: 'active',
      },
      {
        idea_id: 'security_001',
        agent_type: 'Security Expert',
        title: 'AES-256 Symmetric Field Encryption',
        summary: 'Encrypt PII fields in-memory before database persistence',
        reasoning: 'Secures client database backups against database breach leak vectors.',
        advantages: ['Robust encryption compliance', 'No plaintext stored in db'],
        disadvantages: ['Encryption compute overhead', 'Breaks database searching on PII fields'],
        risks: ['Key leakage renders entire dataset unreadable'],
        assumptions: ['AWS KMS handles key rotations securely'],
        required_resources: ['AWS KMS integrations', 'Crypto helper utility classes'],
        confidence: 0.92,
        evidence: ['AES-256 KMS encryption yields standard compliance requirements'],
        references: ['NIST Cryptographic Guidelines v4'],
        category: 'Security',
        status: 'active',
      },
    ];

    const mockClusters = [
      { cluster_id: 'C001', name: 'Data Processing Ingestion', description: 'Ideas focusing on processing source stream data inputs', idea_ids: ['analyst_001'], average_confidence: 0.89, total_support: 2 },
      { cluster_id: 'C002', name: 'Scoring Optimization & Caching', description: 'Caching algorithms to minimize operational latency', idea_ids: ['engineer_001'], average_confidence: 0.94, total_support: 4 },
      { cluster_id: 'C003', name: 'Security & PII Data Encryption', description: 'Threat modeling and credential storage mechanisms', idea_ids: ['security_001'], average_confidence: 0.92, total_support: 3 },
    ];

    const mockFusions = [
      {
        fusion_id: 'F001',
        title: 'Secure High-Performance Caching & Stream Pipeline',
        description: 'Combines real-time Kafka stream ingestion with a Redis scoring cache and AES-256 client PII encryption.',
        source_ideas: ['analyst_001', 'engineer_001', 'security_001'],
        how_combined: 'Stream parsed inputs populate the DB directly, scoring reads hit Cache, all user metrics are encrypted.',
        strengths: ['Low sub-50ms latency', 'GDPR compliant', 'High throughput'],
        weaknesses: ['Complex infrastructure stack', 'High cloud operational cost'],
        confidence: 0.93,
      }
    ];

    const mockDiscussion: DiscussionRound[] = [
      {
        round: 1,
        posts: [
          {
            id: 'p1',
            agent_type: 'Researcher',
            text: 'I fully support the Cache-Stream hybrid design. Stream architectures reduce input bottlenecks by 40%.',
            timestamp: '00:15',
            votes: 5,
            replies: [
              { agent: 'Analyst', text: 'Agree. Ingestion metrics remain stable even under surge volumes.' }
            ]
          },
          {
            id: 'p2',
            agent_type: 'Critic',
            text: 'We must be careful with cache invalidation rules. Stale caching degrades user prediction outputs.',
            timestamp: '00:23',
            votes: 3,
            replies: [
              { agent: 'Engineer', text: 'We will enforce TTL expiry values of 1 hour max to limit stale items.' }
            ]
          }
        ]
      }
    ];

    const mockCandidates = [
      {
        candidate_id: 'CAND_1',
        title: 'Secure High-Performance Caching & Stream Pipeline',
        strengths: ['Sub-50ms Latency', 'Robust Encryption', 'Scales dynamically'],
        weaknesses: ['High operational cost', 'Complex configuration'],
        tradeoffs: ['Incur higher cost to guarantee sub-50ms response times'],
        confidence: 0.93,
      }
    ];

    const mockFinal: FinalOutput = {
      executive_summary: `We successfully deliberated a solution for ${session.title}. The solution uses Kafka Stream architecture, a cluster scoring Cache, and AES-256 encryption.`,
      problem: mockProblem.problem,
      selected_solution: {
        title: 'Secure Caching & Streaming Hybrid Pipeline',
        description: 'Integrates real-time stream ingestion parsing with Redis score databases, maintaining absolute GDPR compliance.'
      },
      reason: 'Delivers the highest balanced confidence score (93%) while satisfying the strict sub-250ms latency requirement.',
      tradeoffs: ['High computation capacity traded for extremely low execution latency'],
      implementation_plan: [
        { phase: 1, title: 'Kafka & Redis Core setup', tasks: ['Provision resources', 'Setup connection pools'], estimated_effort: '2 weeks' },
        { phase: 2, title: 'Algorithms & Encryption wrap', tasks: ['Encrypt fields', 'Implement scoring logic'], estimated_effort: '2 weeks' },
      ],
      potential_risks: [
        { risk: 'Cache eviction spikes database load', mitigation: 'Set soft rate limits and cascade pools', severity: 'medium' }
      ],
      confidence: 0.93,
      alternative_solutions: [
        { title: 'Standard RDS Database Pipeline', reason_not_selected: 'Latency benchmark exceeded 500ms under load tests' }
      ]
    };

    set({
      status: 'completed',
      activeProject: session.title,
      progressPercent: 100,
      activeStage: 'final_output',
      problemUnderstanding: mockProblem,
      subproblems: mockSubproblems,
      ideas: mockIdeas,
      clusters: mockClusters,
      fusions: mockFusions,
      discussionRounds: mockDiscussion,
      judgeCandidates: mockCandidates,
      finalOutput: mockFinal,
      confidenceHistory: [
        { stage: 'Idea Gen', confidence: 0.89 },
        { stage: 'Clustering', confidence: 0.91 },
        { stage: 'Discussion', confidence: 0.90 },
        { stage: 'Fusion', confidence: 0.93 },
        { stage: 'Judge', confidence: 0.93 },
      ],
      agents: get().agents.map(a => ({ ...a, status: 'done', progress: 100, ideasCount: a.agent_id === 'judge' || a.agent_id === 'moderator' ? 0 : 3 })),
      memoryUsage: { session: '241 KB', knowledgePool: '894 KB', vectorIndex: '1.2 MB' },
    });
  },
}));
