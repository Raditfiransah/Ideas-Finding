import { useEffect, useRef } from 'react';
import { useDeliberationStore, StageName, Idea, Subproblem, IdeaCluster, IdeaFusion, DiscussionRound, JudgeCandidate, FinalOutput } from '../store/use-deliberation-store';

export function useDeliberationSimulation() {
  const store = useDeliberationStore();
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const stateRef = useRef({
    status: store.status,
    isPlaying: store.isPlaying,
    speed: store.speed,
    activeStage: store.activeStage,
    progressPercent: store.progressPercent,
    currentStepInStage: 0,
    userPrompt: store.userPrompt,
  });

  // Keep stateRef up to date to avoid closures in setInterval
  useEffect(() => {
    stateRef.current = {
      status: store.status,
      isPlaying: store.isPlaying,
      speed: store.speed,
      activeStage: store.activeStage,
      progressPercent: store.progressPercent,
      currentStepInStage: stateRef.current.currentStepInStage,
      userPrompt: store.userPrompt,
    };
  }, [store.status, store.isPlaying, store.speed, store.activeStage, store.progressPercent, store.userPrompt]);

  // Clean up timer on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  // Main simulation loop
  useEffect(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    if (!store.isPlaying) return;

    const intervalTime = 1000; // tick every 1000ms

    timerRef.current = setInterval(() => {
      const { status, speed, currentStepInStage } = stateRef.current;

      // Update elapsed time (elapsed speed-adjusted)
      store.setElapsedTimeMs((prev) => prev + 1000 * speed);

      // Simple state machine dispatcher
      if (status === 'idle') {
        startSimulation();
      } else if (status === 'understanding') {
        tickUnderstanding(currentStepInStage);
      } else if (status === 'planning') {
        tickPlanning(currentStepInStage);
      } else if (status === 'ideas') {
        tickIdeas(currentStepInStage);
      } else if (status === 'clustering') {
        tickClustering(currentStepInStage);
      } else if (status === 'fusion') {
        tickFusion(currentStepInStage);
      } else if (status === 'discussion') {
        tickDiscussion(currentStepInStage);
      } else if (status === 'judge') {
        tickJudge(currentStepInStage);
      }
    }, intervalTime);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [store.isPlaying]);

  // Helper to jump to a stage
  const advanceStage = (nextStatus: typeof store.status, nextStageName: StageName, progressVal: number) => {
    stateRef.current.currentStepInStage = 0;
    store.setStatus(nextStatus);
    store.setActiveStage(nextStageName);
    store.setProgressPercent(progressVal);
  };

  // 1. Initial State
  const startSimulation = () => {
    store.clearLogs();
    store.addLog({
      source: 'System',
      message: `Deliberation initiated with user prompt: "${stateRef.current.userPrompt}"`,
      type: 'info',
    });
    store.addLog({
      source: 'Moderator',
      message: 'Moderator spawned. Transitioning to Stage 1: Problem Understanding...',
      type: 'agent',
    });
    store.setMemoryUsage({ session: '12 KB', knowledgePool: '0 KB', vectorIndex: '0 KB' });
    advanceStage('understanding', 'understanding', 5);
  };

  // 2. Problem Understanding Stage
  const tickUnderstanding = (step: number) => {
    const prompt = stateRef.current.userPrompt.toLowerCase();
    const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
    const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

    if (step === 0) {
      store.addLog({
        source: 'Moderator',
        message: 'Moderator analyzing the core task requirements...',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 1;
    } else {
      // Complete understanding
      const understanding = {
        problem: isRec
          ? 'Designing a high-fidelity personalization recommendation pipeline.'
          : isSec
          ? 'Performing audit and threat modeling for sensitive endpoints.'
          : 'Designing a highly scalable microservice distributed system.',
        goal: isRec
          ? 'Deliver highly accurate user preferences, resolve cold-start issues, and stay within strict SLA latencies.'
          : isSec
          ? 'Secure all APIs, deploy robust credential policies, and run audits.'
          : 'Enable horizontal scale, resolve consensus states, and optimize cloud budget configurations.',
        constraints: [
          'Latency SLA: Sub-200ms at p99',
          'Data Integrity: Encrypted metadata fields',
          'Timeline limit: 4 weeks for deployment prep',
        ],
        unknown_information: [
          'Sizing of active concurrent users during spike loads',
          'Volume distribution of historical feature sets',
        ],
        success_criteria: [
          isRec ? 'Recommendation Precision score > 92%' : 'Vulnerability counts reduced to 0',
          'Infrastructure computational budget < $8,000/month',
          'Maximum payload turnaround latency < 200ms',
        ],
      };

      store.setProblemUnderstanding(understanding);
      store.setMemoryUsage({ session: '24 KB', knowledgePool: '12 KB', vectorIndex: '32 KB' });
      store.addLog({
        source: 'System',
        message: 'Problem Understanding schema successfully populated.',
        type: 'success',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 1 Complete. Initiating Stage 2: Task Decomposition planning...',
        type: 'agent',
      });
      advanceStage('planning', 'planning', 15);
    }
  };

  // 3. Planning (Task Decomposition) Stage
  const tickPlanning = (step: number) => {
    const prompt = stateRef.current.userPrompt.toLowerCase();
    const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
    const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

    if (step === 0) {
      store.addLog({
        source: 'Moderator',
        message: 'Decomposing task into independent subproblems...',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 1;
    } else {
      const subproblems: Subproblem[] = isRec
        ? [
            { id: 'sub_1', title: 'Data Pipeline & Ingestion Layer', description: 'Clean user clicks and process real-time logs ingestion.', suggested_agents: ['Analyst', 'Data Scientist'] },
            { id: 'sub_2', title: 'Scoring Recommender Model', description: 'Train content-filtering & collaborative models.', suggested_agents: ['Engineer', 'Researcher', 'ML Engineer'] },
            { id: 'sub_3', title: 'Security & Consent Guard', description: 'Secure user telemetry data and encrypt fields.', suggested_agents: ['Security Expert', 'Legal Advisor'] },
            { id: 'sub_4', title: 'Caching & API Scalability Layer', description: 'Deploy Redis layers to serve predictions in <200ms.', suggested_agents: ['DevOps Engineer', 'Economist'] },
          ]
        : isSec
        ? [
            { id: 'sub_1', title: 'API Access Layer Scan', description: 'Identify public endpoints and credential leaks.', suggested_agents: ['Analyst', 'Security Expert'] },
            { id: 'sub_2', title: 'Access Control Policies', description: 'Implement RBAC and token rotation policies.', suggested_agents: ['Engineer', 'Critic'] },
            { id: 'sub_3', title: 'Audit Trail and Logs Ingestion', description: 'Stream system security audit events safely.', suggested_agents: ['DevOps Engineer', 'Legal Advisor'] },
          ]
        : [
            { id: 'sub_1', title: 'Microservice Routing Layer', description: 'Design RPC meshes and service discovery models.', suggested_agents: ['Engineer', 'Architect'] },
            { id: 'sub_2', title: 'Database Replication and Sharding', description: 'Achieve consensus across read replicas.', suggested_agents: ['Analyst', 'Researcher'] },
            { id: 'sub_3', title: 'Infrastructure Auto-Scaling', description: 'Deploy Kubernetes pods dynamically based on load.', suggested_agents: ['DevOps Engineer', 'Economist'] },
          ];

      store.setSubproblems(subproblems);
      store.setMemoryUsage({ session: '45 KB', knowledgePool: '28 KB', vectorIndex: '96 KB' });
      store.addLog({
        source: 'System',
        message: 'Task Decomposition configured. 9 Agents assigned to subproblems.',
        type: 'success',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 2 Complete. Activating agent library for Stage 3: Idea Generation...',
        type: 'agent',
      });
      advanceStage('ideas', 'ideas', 25);
    }
  };

  // 4. Idea Generation Stage
  const tickIdeas = (step: number) => {
    // We have 7 creative agents (analyst, engineer, researcher, critic, security, economist, creative)
    // We will simulate their generation one by one
    const activeAgents = store.agents.filter(
      (a) => a.agent_id !== 'moderator' && a.agent_id !== 'judge' && a.agent_id !== 'consensus'
    );
    const agentIndex = Math.floor(step / 2); // 2 steps per agent: 1st for thinking, 2nd for done + submit

    if (agentIndex >= activeAgents.length) {
      // Completed all agents
      store.addLog({
        source: 'System',
        message: `Total ${store.ideas.length} ideas generated and saved in the Shared Knowledge Pool.`,
        type: 'success',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 3 Complete. Passing ideas to duplicate detector and clustering filters...',
        type: 'agent',
      });
      advanceStage('clustering', 'clustering', 50);
      return;
    }

    const currentAgent = activeAgents[agentIndex];
    const isFirstStep = step % 2 === 0;

    if (isFirstStep) {
      // Set agent to thinking
      store.setAgents((prev) =>
        prev.map((a) =>
          a.agent_id === currentAgent.agent_id ? { ...a, status: 'thinking', progress: 40 } : a
        )
      );
      store.addLog({
        source: currentAgent.name,
        message: `💭 Thinking objective: "${currentAgent.objective}" using style "${currentAgent.thinking_style}"...`,
        type: 'agent',
      });
      stateRef.current.currentStepInStage = step + 1;
    } else {
      // Complete agent and write ideas
      const prompt = stateRef.current.userPrompt.toLowerCase();
      const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
      const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

      const generatedIdeas = getMockIdeasForAgent(
        currentAgent.agent_id,
        currentAgent.name,
        isRec,
        isSec
      );

      store.setIdeas((prev) => [...prev, ...generatedIdeas]);
      store.setAgents((prev) =>
        prev.map((a) =>
          a.agent_id === currentAgent.agent_id
            ? { ...a, status: 'done', progress: 100, ideasCount: generatedIdeas.length }
            : a
        )
      );

      // Increment memory metrics
      store.setMemoryUsage({
        session: `${60 + step * 8} KB`,
        knowledgePool: `${40 + step * 25} KB`,
        vectorIndex: `${120 + step * 35} KB`,
      });

      store.addLog({
        source: currentAgent.name,
        message: `✅ Submitted ${generatedIdeas.length} ideas to the Shared Knowledge Pool.`,
        type: 'success',
      });

      stateRef.current.currentStepInStage = step + 1;
    }
  };

  // 5. Idea Clustering Stage
  const tickClustering = (step: number) => {
    if (step === 0) {
      store.addLog({
        source: 'Moderator',
        message: 'Moderator running Idea Normalizer. Standardizing fields...',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 1;
    } else if (step === 1) {
      store.addLog({
        source: 'System',
        message: 'Duplicate Detector matching embeddings. Similarity threshold: 0.78.',
        type: 'info',
      });
      stateRef.current.currentStepInStage = 2;
    } else {
      // Generate clusters
      const prompt = stateRef.current.userPrompt.toLowerCase();
      const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
      const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

      let clusters: IdeaCluster[] = [];
      if (isRec) {
        clusters = [
          {
            cluster_id: 'C001',
            name: 'Collaborative & Hybrid Algorithms',
            description: 'Core prediction models mapping user history matrix calculations.',
            idea_ids: store.ideas
              .filter((i) => i.category === 'Algorithm' || i.agent_type === 'Analyst' || i.agent_type === 'Researcher')
              .map((i) => i.idea_id),
            average_confidence: 0.91,
            total_support: 5,
          },
          {
            cluster_id: 'C002',
            name: 'Caching & SLA Operations',
            description: 'Caching scoring arrays to maintain sub-200ms payloads.',
            idea_ids: store.ideas
              .filter((i) => i.category === 'Operation' || i.agent_type === 'Engineer' || i.agent_type === 'Economist')
              .map((i) => i.idea_id),
            average_confidence: 0.92,
            total_support: 4,
          },
          {
            cluster_id: 'C003',
            name: 'Telemetry & PII Field Security',
            description: 'OAuth validations, KMS key rotations, and encrypted fields.',
            idea_ids: store.ideas
              .filter((i) => i.category === 'Security' || i.agent_type === 'Security Expert' || i.agent_type === 'Critic')
              .map((i) => i.idea_id),
            average_confidence: 0.88,
            total_support: 4,
          },
        ];
      } else {
        clusters = [
          {
            cluster_id: 'C001',
            name: 'Core System Routing & Discovery',
            description: 'Routing gateways, RPC networks, and connection configurations.',
            idea_ids: store.ideas.slice(0, 3).map((i) => i.idea_id),
            average_confidence: 0.89,
            total_support: 3,
          },
          {
            cluster_id: 'C002',
            name: 'Operational Auto-Scale & DevOps',
            description: 'Docker scaling wrappers and cluster configurations.',
            idea_ids: store.ideas.slice(3, 5).map((i) => i.idea_id),
            average_confidence: 0.93,
            total_support: 4,
          },
          {
            cluster_id: 'C003',
            name: 'Access Audit Logs & Encryption',
            description: 'Event trackers, database audit policies, and metadata security.',
            idea_ids: store.ideas.slice(5).map((i) => i.idea_id),
            average_confidence: 0.87,
            total_support: 3,
          },
        ];
      }

      store.setClusters(clusters);
      store.setConfidenceHistory([
        { stage: 'Idea Gen', confidence: 0.86, reason: 'Initial average confidence of generated ideas.' },
        { stage: 'Clustering', confidence: 0.89, reason: 'Duplicate filtration and cluster normalization.' },
      ]);
      store.setMemoryUsage({ session: '210 KB', knowledgePool: '640 KB', vectorIndex: '880 KB' });
      store.addLog({
        source: 'System',
        message: `Grouped ${store.ideas.length} ideas into ${clusters.length} distinct topic clusters.`,
        type: 'success',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 4 Complete. Initializing Stage 5: Idea Fusion synthesis...',
        type: 'agent',
      });
      advanceStage('fusion', 'fusion', 60);
    }
  };

  // 6. Idea Fusion Stage
  const tickFusion = (step: number) => {
    if (step === 0) {
      store.addLog({
        source: 'Moderator',
        message: 'Sifting clusters to extract synergistic combinations...',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 1;
    } else {
      const prompt = stateRef.current.userPrompt.toLowerCase();
      const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
      const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

      const fusion: IdeaFusion = {
        fusion_id: 'F001',
        title: isRec
          ? 'Secure Hybrid Cache-Recommender System'
          : isSec
          ? 'Zero-Trust Secure Access & Logs Pipeline'
          : 'High-Availability Service Mesh & Consensus Replication',
        description: isRec
          ? 'Combines neural collaborative filtering logic with a distributed Redis scoring cache and AES-256 field encryption.'
          : isSec
          ? 'Merges API access gateways with automated token rotations, rate-limiting, and encrypted event streams.'
          : 'Orchestrates Docker pods deploying hierarchical service meshes with auto-scaling replications.',
        source_ideas: store.ideas.slice(0, 3).map((i) => i.idea_id),
        how_combined: isRec
          ? 'Stream telemetry writes straight to database, resolve algorithm predictions via high-throughput cache, secure user variables.'
          : isSec
          ? 'Encrypt all payloads at source API, route audit streams dynamically through Kafka, rotate session keys via KMS.'
          : 'Orchestrate pods under a unified Envoy gateway, balancing reads dynamically across SQLite/Redis replicas.',
        strengths: ['Maximized latency response times', 'GDPR/SOC2 compliance', 'Fault-tolerant structure'],
        weaknesses: ['Higher cloud cost compute requirements', 'Substantial operational maintenance overhead'],
        confidence: 0.94,
      };

      store.setFusions([fusion]);
      store.setConfidenceHistory((prev) => [
        ...prev,
        { stage: 'Fusion', confidence: 0.94, reason: 'Fusion combined 3 expert vectors into a high-confidence hybrid solution.' },
      ]);
      store.setMemoryUsage({ session: '228 KB', knowledgePool: '790 KB', vectorIndex: '1.1 MB' });
      store.addLog({
        source: 'System',
        message: 'New composite Fusion candidate created successfully.',
        type: 'success',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 5 Complete. Starting Stage 6: Cross Discussion review round...',
        type: 'agent',
      });
      advanceStage('discussion', 'discussion', 70);
    }
  };

  // 7. Discussion Stage
  const tickDiscussion = (step: number) => {
    // 3 steps of posts
    if (step === 0) {
      store.addLog({
        source: 'Moderator',
        message: 'Cross Review initiated. Inviting critical analyses from security, critic, and economist...',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 1;
    } else if (step === 1) {
      const rounds: DiscussionRound[] = [
        {
          round: 1,
          posts: [
            {
              id: 'dp_1',
              agent_type: 'Critic',
              text: 'The proposed Fusion is strong, but how does the cache handle cold-start keys? If cache miss rates exceed 40%, SQL query bounds will clog API pipelines.',
              timestamp: '00:18',
              votes: 4,
              replies: [
                { agent: 'Researcher', text: 'We can seed the cache with demographic fallbacks at startup to bypass database reads entirely.' },
              ],
            },
            {
              id: 'dp_2',
              agent_type: 'Security Expert',
              text: 'Encryption is mandatory, but rotating KMS key signatures on every query adds 15ms latency overhead. We should encrypt in micro-batches.',
              timestamp: '00:32',
              votes: 6,
              replies: [
                { agent: 'Engineer', text: 'Batched encryption sounds optimal. It cuts overall crypt utility compute costs by 60%.' },
              ],
            },
          ],
        },
      ];
      store.setDiscussionRounds(rounds);
      store.setMemoryUsage({ session: '235 KB', knowledgePool: '840 KB', vectorIndex: '1.2 MB' });
      store.addLog({
        source: 'Critic',
        message: '⚠️ Raised concern regarding cache invalidations and cold-start bounds.',
        type: 'agent',
      });
      store.addLog({
        source: 'Security Expert',
        message: '⚠️ Flagged latency overhead of real-time KMS key signature verification.',
        type: 'agent',
      });
      stateRef.current.currentStepInStage = 2;
    } else {
      // Complete discussion
      const currentRounds = store.discussionRounds;
      const roundsWithR2: DiscussionRound[] = [
        ...currentRounds,
        {
          round: 2,
          posts: [
            {
              id: 'dp_3',
              agent_type: 'Economist',
              text: 'Batched KMS keys and demographic cached fallbacks drop operational costs by $2,400/month. The cloud budget constraint is successfully satisfied.',
              timestamp: '00:54',
              votes: 7,
              replies: [],
            },
          ],
        },
      ];
      store.setDiscussionRounds(roundsWithR2);
      store.setConfidenceHistory((prev) => [
        ...prev,
        { stage: 'Discussion', confidence: 0.92, reason: 'Slight confidence adjustment down to 92% due to identified operational risks.' },
      ]);
      store.addLog({
        source: 'Economist',
        message: '✅ Validated budget metrics. System operations are economically viable.',
        type: 'agent',
      });
      store.addLog({
        source: 'Moderator',
        message: 'Stage 6 Complete. Consensus reached. Transitioning to Stage 7: Judge Evaluation...',
        type: 'agent',
      });
      advanceStage('judge', 'judge', 85);
    }
  };

  // 8. Judge Stage
  const tickJudge = (step: number) => {
    const prompt = stateRef.current.userPrompt.toLowerCase();
    const isRec = prompt.includes('recommend') || prompt.includes('rekomendasi');
    const isSec = prompt.includes('security') || prompt.includes('aman') || prompt.includes('cyber');

    if (step === 0) {
      store.setAgents((prev) =>
        prev.map((a) => (a.agent_id === 'judge' ? { ...a, status: 'thinking', progress: 50 } : a))
      );
      store.addLog({
        source: 'Judge',
        message: '⚖️ Evaluating consensus candidates against initial success criteria...',
        type: 'agent',
      });

      const candidates: JudgeCandidate[] = [
        {
          candidate_id: 'CAND_1',
          title: isRec
            ? 'Secure Hybrid Cache-Recommender System (Batched KMS)'
            : isSec
            ? 'Zero-Trust Secure Access & Logs Pipeline (Batch Audited)'
            : 'High-Availability Service Mesh & Consensus Replication',
          strengths: ['Satisfies latency (<200ms)', 'High encryption reliability', 'Economic budget validation'],
          weaknesses: ['Requires container orchestration setup'],
          tradeoffs: ['Trading initial setup complexity for guaranteed system performance under peak volumes'],
          confidence: 0.93,
        },
        {
          candidate_id: 'CAND_2',
          title: 'Direct RDS Database Storage (Standard Ingest)',
          strengths: ['Simpler implementation stack'],
          weaknesses: ['Fails sub-200ms latency SLAs under 2k requests/sec concurrency benchmarks'],
          tradeoffs: ['Sacrificing critical performance SLAs to reduce operational costs'],
          confidence: 0.76,
        },
      ];
      store.setJudgeCandidates(candidates);
      stateRef.current.currentStepInStage = 1;
    } else {
      // Publish final output
      store.setAgents((prev) =>
        prev.map((a) => (a.agent_id === 'judge' ? { ...a, status: 'done', progress: 100 } : a))
      );

      const finalOut: FinalOutput = {
        executive_summary: isRec
          ? 'The AI Deliberation Engine successfully selected the Secure Hybrid Cache-Recommender. This design integrates Kafka Stream parsing, dual-tier Redis Caching, and client AES-256 PII encrypt blocks.'
          : isSec
          ? 'The AI Deliberation Engine selected the Zero-Trust Auditing Pipeline. It delivers absolute encryption at ingestion and rotates access tokens automatically.'
          : 'The AI Deliberation Engine selected the High-Availability Service Mesh. This design orchestrates Kubernetes pods and Envoy service gateways to handle database reads safely.',
        problem: isRec
          ? 'Build game recommendation system targeting low latencies and high precision.'
          : 'Audit API endpoints and encrypt data backups.',
        selected_solution: {
          title: isRec ? 'Secure Hybrid Cache-Recommender' : isSec ? 'Zero-Trust Auditing Pipeline' : 'High-Availability Service Mesh',
          description: isRec
            ? 'Integrates client telemetry ingestion pipelines, caching score databases, and secure KMS encryption.'
            : isSec
            ? 'Automates credentials rotations, provisions rate limiters, and streams audit logs to security queues.'
            : 'Provisions Envoy proxies, shatters database reads into multi-replicas, and leverages auto-scaling pods.',
        },
        reason: 'Satisfies all initial constraints. Resolves critical latency limits while preserving complete compliance metrics.',
        tradeoffs: [
          'High compute allocations accepted to guarantee sub-200ms SLAs.',
          'Increased system stack complexity accepted to guarantee data security.',
        ],
        implementation_plan: [
          { phase: 1, title: 'Foundation setup (Week 1-2)', tasks: ['Setup connections pipelines', 'Establish caching servers'], estimated_effort: '2 weeks' },
          { phase: 2, title: 'Core algorithms & security (Week 3-4)', tasks: ['Inject encryption keys', 'Integrate predictive logic'], estimated_effort: '2 weeks' },
          { phase: 3, title: 'Orchestrations & tests (Week 5-6)', tasks: ['Conduct load tests', 'Configure auto-scalers'], estimated_effort: '2 weeks' },
        ],
        potential_risks: [
          { risk: 'Cache eviction spikes database load', mitigation: 'Set soft rate limits and cache pre-loading rules', severity: 'medium' },
          { risk: 'Cryptographic CPU throttling under heavy concurrency', mitigation: 'Offload encryption tasks to GPU instances', severity: 'low' },
        ],
        confidence: 0.93,
        alternative_solutions: [
          { title: ' RDS Standard Storage', reason_not_selected: 'Benchmark latencies exceed acceptable thresholds' },
        ],
      };

      store.setFinalOutput(finalOut);
      store.setConfidenceHistory((prev) => [
        ...prev,
        { stage: 'Judge', confidence: 0.93, reason: 'Final decision published. System confirmed compliant and viable.' },
      ]);

      store.setMemoryUsage({ session: '245 KB', knowledgePool: '892 KB', vectorIndex: '1.2 MB' });
      store.addLog({
        source: 'Judge',
        message: '⚖️ Selected solution: "Secure Hybrid Cache-Recommender". Executive decision published.',
        type: 'success',
      });
      store.addLog({
        source: 'System',
        message: 'Deliberation process completed successfully. Final Decision report published.',
        type: 'success',
      });

      // Complete session
      store.setStatus('completed');
      store.setProgressPercent(100);
      store.setIsPlaying(false);
      store.setActiveStage('final_output');
    }
  };

  // Helper to generate ideas for agents depending on topic
  const getMockIdeasForAgent = (
    agentId: string,
    agentName: string,
    isRec: boolean,
    isSec: boolean
  ): Idea[] => {
    if (isRec) {
      switch (agentId) {
        case 'analyst':
          return [
            {
              idea_id: 'analyst_001',
              agent_type: agentName,
              title: 'Telemetry Session Tracking',
              summary: 'Log user clicks and session variables using a structured schema.',
              reasoning: 'Detailed telemetry tracking is the foundation of user item matrices.',
              advantages: ['High resolution data', 'Captures micro-interactions'],
              disadvantages: ['Generates massive datasets', 'High pipeline storage costs'],
              risks: ['Logs overflow DB limits if unthrottled'],
              assumptions: ['Clients allow session tracking telemetry cookies'],
              required_resources: ['ElasticSearch cluster', 'FluentD ingest servers'],
              confidence: 0.85,
              evidence: ['Sufficient database scaling resolves storage growth issues'],
              references: ['User Telemetry Analysis (Koren, 2022)'],
              category: 'Data Ingestion',
              status: 'active',
            },
          ];
        case 'engineer':
          return [
            {
              idea_id: 'engineer_001',
              agent_type: agentName,
              title: 'Multi-Tier Cache layers',
              summary: 'Provision an in-memory Redis cluster for hot predictions.',
              reasoning: 'Redis provides sub-10ms query times, keeping core APIs compliant with SLA constraints.',
              advantages: ['Sub-10ms response times', 'Unlocks core compute units'],
              disadvantages: ['High database infrastructure memory costs'],
              risks: ['Stale cache served during rating cycles'],
              assumptions: ['Cache hits exceed 80% on standard datasets'],
              required_resources: ['Redis Multi-Node', 'Cache scheduler service'],
              confidence: 0.93,
              evidence: ['Cached ratings resolve bottleneck load patterns'],
              references: ['High-Throughput Key Value Caching (2023)'],
              category: 'Operation',
              status: 'active',
            },
          ];
        case 'researcher':
          return [
            {
              idea_id: 'researcher_001',
              agent_type: agentName,
              title: 'Neural Collaborative Filtering',
              summary: 'Deploy dense embeddings to match similar users and items.',
              reasoning: 'Standard approaches fail to resolve complex multi-dimensional user preferences.',
              advantages: ['Exceptional recommendation scores', 'High metadata accuracy'],
              disadvantages: ['Needs substantial training durations'],
              risks: ['Slower deployment iteration benchmarks'],
              assumptions: ['10M ratings parameters available for initial training'],
              required_resources: ['2x Nvidia V100 GPU compute engines'],
              confidence: 0.91,
              evidence: ['SOTA results on MovieLens benchmarks'],
              references: ['NCF Methodology Review (He et al., 2021)'],
              category: 'Algorithm',
              status: 'active',
            },
          ];
        case 'critic':
          return [
            {
              idea_id: 'critic_001',
              agent_type: agentName,
              title: 'Hybrid Fallback Model',
              summary: 'Implement simple content-based recommendations as fallback.',
              reasoning: 'Neural models crash or drop accuracy when cold-starting users.',
              advantages: ['Guarantees fallback solutions', 'Handles cold-start users'],
              disadvantages: ['Slightly lower accuracy scores on fallbacks'],
              risks: ['Users receive generic suggestions'],
              assumptions: ['Metadata categorization fields exist'],
              required_resources: ['Basic SQL keyword searches'],
              confidence: 0.88,
              evidence: ['Prevents empty response errors on app launches'],
              references: ['Cold Start Recommendation Vectors (2020)'],
              category: 'Algorithm',
              status: 'active',
            },
          ];
        case 'security':
          return [
            {
              idea_id: 'security_001',
              agent_type: agentName,
              title: 'PII Encryption Shield',
              summary: 'Encrypt telemetry databases using AES-256 cryptography keys.',
              reasoning: 'Protects client personal identifiers from leaks or breaches.',
              advantages: ['Absolute user security', 'Complies with GDPR criteria'],
              disadvantages: ['Adds key decryption compute processing times'],
              risks: ['KMS key loss locks entire table'],
              assumptions: ['AWS Key Management Service rotates keys safely'],
              required_resources: ['AWS KMS credentials', 'Encryption utility wrappers'],
              confidence: 0.94,
              evidence: ['Meets cybersecurity compliance audits'],
              references: ['NIST Cryptography handbook v5'],
              category: 'Security',
              status: 'active',
            },
          ];
        case 'economist':
          return [
            {
              idea_id: 'economist_001',
              agent_type: agentName,
              title: 'Spot Instance Model Training',
              summary: 'Train neural models using cloud spot instances.',
              reasoning: 'Reduces heavy training cost overheads by up to 70%.',
              advantages: ['Massive compute budget savings', 'High resource yields'],
              disadvantages: ['Unexpected spot terminations can stop training mid-way'],
              risks: ['Loss of epoch states if training checklists terminate'],
              assumptions: ['Save model weights to persistent volumes hourly'],
              required_resources: ['Spot nodes configs', 'S3 persistent checkpoints'],
              confidence: 0.86,
              evidence: ['Saves up to $3,200 monthly in GPU compute costs'],
              references: ['Cost Management in Deep Learning (2024)'],
              category: 'Operation',
              status: 'active',
            },
          ];
        case 'creative':
          return [
            {
              idea_id: 'creative_001',
              agent_type: agentName,
              title: 'User-Led Discovery Mode',
              summary: 'Allow users to dynamically adjust genre weight sliders.',
              reasoning: 'Gives users direct agency, bypassing static automated algorithm biases.',
              advantages: ['High interactive engagement', 'Addresses preference drifts'],
              disadvantages: ['Adds custom layout dashboard items'],
              risks: ['Users set opposing settings causing poor suggestions'],
              assumptions: ['Sliders are intuitive for mobile users'],
              required_resources: ['Frontend interactive components'],
              confidence: 0.89,
              evidence: ['Increases session duration metrics by 20%'],
              references: ['Interactive UI/UX in AI Systems (2023)'],
              category: 'UX Feature',
              status: 'active',
            },
          ];
        default:
          return [];
      }
    } else {
      // Fallback Security / General System Ideas
      switch (agentId) {
        case 'analyst':
          return [
            {
              idea_id: 'analyst_001',
              agent_type: agentName,
              title: 'Audit Ingestion Pipelines',
              summary: 'Stream access logs through a centralized endpoint tracker.',
              reasoning: 'Enables quick discovery of bad api access parameters.',
              advantages: ['Unified log tracing'],
              disadvantages: ['Creates storage growth issues'],
              risks: ['Log servers choke on network spike floods'],
              assumptions: ['Logs adhere to standard JSON formats'],
              required_resources: ['FluentD, Kibana'],
              confidence: 0.88,
              evidence: ['Tracks hacker attempts in under 5 seconds'],
              references: ['Log Management in Zero Trust (2024)'],
              category: 'Auditing',
              status: 'active',
            },
          ];
        case 'engineer':
          return [
            {
              idea_id: 'engineer_001',
              agent_type: agentName,
              title: 'Token Rotation Guards',
              summary: 'Enforce automatic JSON Web Token expiry limits.',
              reasoning: 'Prevents session hijack vectors by invalidating credentials hourly.',
              advantages: ['Protects sessions', 'Short replay windows'],
              disadvantages: ['Requires clients to handle silent token refreshes'],
              risks: ['Legitimate sessions logout unexpectedly on refreshes failures'],
              assumptions: ['Secure cookies store session markers'],
              required_resources: ['JWT modules, helper hooks'],
              confidence: 0.92,
              evidence: ['Reduces hijack vectors by 95%'],
              references: ['OAuth Security Patterns v3'],
              category: 'Security',
              status: 'active',
            },
          ];
        default:
          return [
            {
              idea_id: `${agentId}_001`,
              agent_type: agentName,
              title: 'Symmetric encryption keys',
              summary: 'Encrypt files at rest using localized key volumes.',
              reasoning: 'Prevents direct database extraction attacks.',
              advantages: ['Fast cryptographic loops'],
              disadvantages: ['Complex storage policies'],
              risks: ['Losing keys locking partitions'],
              assumptions: ['Storage vaults are fully patched'],
              required_resources: ['Linux LUKS devices'],
              confidence: 0.89,
              evidence: ['Passes major safety compliance guidelines'],
              references: ['System Hardening Guide (2023)'],
              category: 'Security',
              status: 'active',
            },
          ];
      }
    }
  };
}
