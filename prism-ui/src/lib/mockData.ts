import type { TreeNode, LiveEvent, DiscoveryPack } from '../types'

const problem = {
  text: `The advent of large language models (LLMs) such as GPT-4 and its successors has revolutionized natural language processing, particularly in generating long-form scientific text. Despite their impressive capabilities, ensuring factual consistency remains a significant challenge. Current methods such as reinforcement learning from human feedback (RLHF) and retrieval-augmented generation (RAG) aim to align outputs with factual correctness, yet they often fall short when it comes to maintaining consistency over long passages of scientific discourse.\n\nThe gap in existing research lies in the limited ability of LLMs to retain factual consistency across extended texts, particularly in the scientific domain where precision and accuracy are paramount. Existing approaches either focus on sentence-level consistency or depend heavily on external dataset retrieval, which can introduce noise and context-switching that disrupts factual coherence.\n\nThe research problem is to develop methodologies that improve factual consistency in LLMs for generating long-form scientific text, ensuring that information remains accurate, coherent, and contextually aligned throughout the document. Successfully tackling these challenges will lead to models that are not only more reliable but also more trusted in producing scientific literature.`,
  rationale: `This problem is novel because it addresses an under-explored area of LLM application, which is the generation of scientifically accurate and consistent long-form text. The novelty lies in focusing not just on factual accuracy at a micro level but ensuring consistency across a macro scale, which is crucial for scientific texts.`,
  scores: { novelty: 7, feasibility: 9, clarity: 10, grounding: 8, impact: 8 },
  feedback: {},
  references: [
    { citation: 'Brown et al. (2020, NeurIPS) - Language Models are Few-Shot Learners', relevance: 'Foundational GPT-3 work establishing the capability baseline for large language models.' },
    { citation: 'Lewis et al. (2020, NeurIPS) - Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks', relevance: 'Establishes RAG as a grounding technique directly relevant to factual consistency.' },
    { citation: 'Ouyang et al. (2022, NeurIPS) - Training Language Models to Follow Instructions with Human Feedback', relevance: 'RLHF methodology used as a baseline alignment approach.' },
  ],
  key_challenges: [
    'Challenge 1: Managing long-range dependencies across multi-paragraph scientific text without losing contextual coherence.',
    'Challenge 2: Integrating domain-specific knowledge seamlessly without introducing hallucinations at context boundaries.',
    'Challenge 3: Evaluating consistency in a quantifiable manner — no gold-standard metric exists for cross-paragraph factual coherence.',
    'Challenge 4: Balancing novelty generation with strict factual accuracy required for scientific publication standards.',
  ],
  technical_steps: [],
  baselines: [],
  datasets: [],
  metrics: [],
  ablations: [],
}

const method = {
  text: `The proposed methodology enhances factual consistency in large language models for long-form scientific text by integrating a real-time fact-checking module and a context-aware memory mechanism. This approach ensures the dynamic incorporation of domain-specific knowledge and retention of long-range dependencies during text generation.\n\n1. Data Preparation: Utilize existing open-access domain-specific corpora such as PubMed and arXiv, enriched with synthetic annotations for factual inconsistencies using automated tools like Snorkel.\n\n2. Model Architecture: Develop a hybrid model architecture combining a transformer-based LLM with a lightweight, parallel fact-checking neural network using an efficient BERT-based model fine-tuned for real-time validation.\n\n3. Dynamic Memory and Fact Tracking: Implement a context-aware memory mechanism using a memory-augmented neural network that efficiently manages key factual information and dependencies.`,
  rationale: `The updated methodology addresses feasibility concerns by optimizing the fact-checking module for real-time performance and utilizing existing datasets with automated annotation tools to reduce data preparation burdens.`,
  scores: { novelty: 6, feasibility: 8, clarity: 9, grounding: 8, impact: 8 },
  feedback: {},
  references: [
    { citation: 'Ratner et al. (2017, NeurIPS) - Snorkel: Rapid Training Data Creation with Weak Supervision', relevance: 'Data annotation framework used for synthetic inconsistency labeling.' },
  ],
  key_challenges: [],
  technical_steps: [
    'Step 1: Collect and preprocess domain-specific corpora from PubMed and arXiv (≥500K documents).',
    'Step 2: Generate synthetic factual inconsistency annotations using Snorkel programmatic labeling functions.',
    'Step 3: Train BERT-large fact-checking module on annotated corpus with binary consistency labels.',
    'Step 4: Integrate fact-checker as a parallel decoder head on LLaMA-3-8B backbone.',
    'Step 5: Implement sliding-window memory buffer (window=2048 tokens) for cross-paragraph state tracking.',
    'Step 6: Fine-tune end-to-end with multi-task objective: language modeling + consistency classification.',
  ],
  baselines: ['GPT-4 (zero-shot)', 'RAG with FAISS', 'RLHF-aligned LLaMA-2', 'SelfCheckGPT'],
  datasets: [],
  metrics: [],
  ablations: [],
}

const experiment = {
  text: `We design a comprehensive experiment to validate the proposed fact-checking integrated LLM for scientific text generation. The hypothesis is that our approach will outperform all baselines by at least 8% on FactScore and 4 ROUGE-L points on held-out scientific abstracts.\n\nDatasets span biomedical (PubMed 500K), physics (arXiv-Physics 200K), and out-of-distribution (ChemRxiv 50K) domains. Evaluation uses FactScore, ROUGE-L, BERTScore-F1, and perplexity as primary metrics, with statistical significance verified via bootstrap resampling (n=1000, p<0.05).\n\nSetup: 4× A100-80GB GPUs, AdamW optimizer, lr=2e-5 with cosine decay, batch=16, 3 training epochs, 5 random seeds reported with mean±std.`,
  rationale: `These datasets cover in-distribution and out-of-distribution generalization. FactScore directly measures factual precision at claim level. Ablations isolate the contribution of each proposed component.`,
  scores: { novelty: 7, feasibility: 9, clarity: 8, grounding: 8, impact: 9 },
  feedback: {},
  references: [
    { citation: 'Min et al. (2023, EMNLP) - FActScoring: Fine-grained Atomic Evaluation of Factual Precision', relevance: 'Primary evaluation metric for factual consistency measurement.' },
  ],
  key_challenges: [],
  technical_steps: [],
  baselines: [],
  datasets: [
    'PubMed 500K — biomedical abstracts + full texts, in-distribution primary benchmark',
    'arXiv-Physics 200K — physics papers, domain transfer evaluation',
    'ChemRxiv 50K — chemistry preprints, out-of-distribution generalization test',
    'SciQ 13.7K — multiple-choice science QA for factual recall evaluation',
  ],
  metrics: ['FactScore (claim-level factual precision)', 'ROUGE-L (fluency)', 'BERTScore-F1 (semantic similarity)', 'Perplexity (language model quality)'],
  ablations: [
    'Ablation 1: Remove fact-checker module → isolates its contribution to consistency.',
    'Ablation 2: Remove memory buffer → shows impact of long-range dependency tracking.',
    'Ablation 3: Single-task training (no consistency loss) → validates multi-task objective.',
    'Ablation 4: Replace BERT-large checker with DistilBERT → efficiency vs. accuracy tradeoff.',
  ],
}

export const MOCK_TREE: TreeNode = {
  id: 'root01',
  prsm_id: 'a1b2c3d4-0000-0000-0000-000000000001',
  timestamp: new Date().toISOString(),
  action: null,
  visits: 4,
  value: 0.84,
  mean_score: 8.4,
  depth: 0,
  meta: { uct_scores: { problem: 8.4, method: 7.5, experiment: 8.1 }, trajectory_path: [], depth: 0, parent_id: null },
  state: { research_goal: 'Improving factual consistency in LLMs for scientific text generation', problem, method, experiment, memory: { last_query: null, problematic_aspects: [], action_count: {}, trajectory_path: [] } },
  children: [
    {
      id: 'node02',
      prsm_id: 'a1b2c3d4-0000-0000-0000-000000000002',
      timestamp: new Date().toISOString(),
      action: 'generate_method',
      visits: 3,
      value: 0.73,
      mean_score: 7.3,
      depth: 1,
      meta: { uct_scores: { problem: 7.2, method: 7.3, experiment: 7.4 }, trajectory_path: ['root01', 'node02'], depth: 1, parent_id: 'root01' },
      state: { research_goal: 'Improving factual consistency in LLMs for scientific text generation', problem, method: { ...method, scores: { novelty: 6, feasibility: 7, clarity: 8, grounding: 7, impact: 7 } }, experiment, memory: { last_query: 'factual consistency LLMs', problematic_aspects: ['method:novelty'], action_count: { generate_method: 1 }, trajectory_path: ['root01', 'node02'] } },
      children: [
        {
          id: 'node03',
          prsm_id: 'a1b2c3d4-0000-0000-0000-000000000003',
          timestamp: new Date().toISOString(),
          action: 'refine_experiment',
          visits: 2,
          value: 0.85,
          mean_score: 8.5,
          depth: 2,
          meta: { uct_scores: { problem: 8.2, method: 7.6, experiment: 8.5 }, trajectory_path: ['root01', 'node02', 'node03'], depth: 2, parent_id: 'node02' },
          state: { research_goal: 'Improving factual consistency in LLMs for scientific text generation', problem, method, experiment: { ...experiment, scores: { novelty: 8, feasibility: 9, clarity: 9, grounding: 8, impact: 9 } }, memory: { last_query: 'adaptive inference compute math reasoning', problematic_aspects: [], action_count: { generate_method: 1, refine_experiment: 1 }, trajectory_path: ['root01', 'node02', 'node03'] } },
          children: [],
        },
      ],
    },
  ],
}

export const MOCK_EVENTS: LiveEvent[] = [
  { id: '9', timestamp: '15:52:59', kind: 'quest.done', detail: 'Discovery Pack ready' },
  { id: '8', timestamp: '15:52:59', kind: 'rollout.complete', detail: 'rollout 3' },
  { id: '7', timestamp: '15:52:59', kind: 'backprop', detail: 'reward 0.753' },
  { id: '6', timestamp: '15:52:57', kind: 'evaluate.complete', detail: '15D avg 7.53' },
  { id: '5', timestamp: '15:52:49', kind: 'expand.action', detail: 'refine experiment' },
  { id: '4', timestamp: '15:52:49', kind: 'rollout.start', detail: 'rollout 2' },
  { id: '3', timestamp: '15:52:30', kind: 'evaluate.complete', detail: '15D avg 8.4' },
  { id: '2', timestamp: '15:52:10', kind: 'rollout.complete', detail: 'rollout 1' },
  { id: '1', timestamp: '15:52:00', kind: 'rollout.start', detail: 'rollout 0' },
]

export const MOCK_PACK: DiscoveryPack = {
  p_score: 8.4,
  m_score: 6.2,
  e_score: 7.8,
  avg_score: 7.5,
  summary: 'Adaptive inference-time search outperforms chain-of-thought on competition math by allocating compute to hard branches — no extra training required.',
  markdown: '# PRISM Discovery Pack\n\n**Topic:** Improving factual consistency in LLMs\n\n---\n\n## [P] Problem Statement\n\nThe advent of large language models...',
}
