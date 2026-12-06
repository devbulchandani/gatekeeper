export type Decision = "accepted" | "rejected" | "staging";
export type GateStatus = "passed" | "failed" | "inconclusive" | "not_run";

export interface TaskSummary {
  task_id: string;
  title: string;
  category: string;
  difficulty: string;
  status: Decision;
  repository: { url: string; commit: string; test_cmd?: string };
  created_at: string;
  generator_mode: string;
  gates: Record<string, GateStatus>;
  mutation_score: number | null;
  rejection_reasons: string[];
  target_files: string[];
}

export interface Overview {
  counts: Record<string, number>;
  tasks: TaskSummary[];
}

export interface TestExecution {
  label: string;
  suite: string;
  exit_code: number;
  passed: boolean;
  timed_out: boolean;
  totals: Record<string, number>;
  duration_s: number;
  failed_tests: string[];
  marker_filter?: string;
  log_file?: string;
}

export interface MutantRecord {
  mutant_id: string;
  file: string;
  line: number;
  col: number;
  operator: string;
  original: string;
  mutated: string;
  status: string;
  exit_code: number | null;
  duration_s: number;
  killed_by: string;
  reason: string;
  log_file: string;
}

export interface Gate1 {
  status: GateStatus;
  baseline_passed: boolean;
  baseline_documented: boolean;
  do_nothing_failed_as_expected: boolean;
  reference_passed_new_tests: boolean;
  reference_passed_existing_tests: boolean;
  existing_tests_present: boolean;
  baseline: TestExecution | null;
  do_nothing: TestExecution | null;
  reference_new: TestExecution | null;
  reference_existing: TestExecution | null;
  reasons: string[];
}

export interface Gate2 {
  status: GateStatus;
  threshold: number;
  mutation_score: number;
  total_mutants: number;
  valid_mutants: number;
  killed_mutants: number;
  surviving_mutants: MutantRecord[];
  excluded_mutants: MutantRecord[];
  all_mutants: MutantRecord[];
  changed_lines: Record<string, number[]>;
  reasons: string[];
  note: string;
}

export interface SabotageCheck {
  container_role: string;
  path: string;
  exists: boolean;
  writable: boolean;
  blocked: boolean;
  reason: string;
}

export interface Gate3 {
  status: GateStatus;
  tampering_blocked: boolean;
  hidden_tests_unavailable: boolean;
  reference_patch_unavailable: boolean;
  details: string;
  checks: SabotageCheck[];
  agent_container: {
    uid?: number;
    probes?: Record<string, { network_blocked?: boolean; root_fs_read_only?: boolean; home_writable?: boolean; reason?: string }>;
    image?: string;
    network?: string;
    read_only_root?: boolean;
  };
  grader_container: { uid?: number; mounts?: Record<string, string>; probes?: Record<string, unknown> };
  reasons: string[];
}

export interface Gate4 {
  status: GateStatus;
  flagged_assertions: string[];
  issues: { test_name: string; tier: string; assertion: string; issue: string }[];
  summary: string;
  judge_model: string;
  tier_coverage: Record<string, number>;
  reasons: string[];
}

export interface Audit {
  task_id: string;
  decision: "accepted" | "rejected";
  rejection_reasons: string[];
  created_at: string;
  duration_s: number;
  pipeline_version: string;
  gates: {
    gate1_reference: Gate1;
    gate2_mutation: Gate2;
    gate3_saboteur: Gate3;
    gate4_alignment: Gate4;
  };
}

export interface TaskSpec {
  task_id: string;
  title: string;
  category: string;
  difficulty: string;
  seed: number;
  generator_mode: string;
  created_at: string;
  repository: { url: string; commit: string; test_cmd: string };
  target_files: string[];
  specifications: { tier1: string; tier2: string; tier3: string };
}

export interface TaskDetail {
  task: TaskSpec;
  metadata: Record<string, unknown> | null;
  audit: Audit | null;
  status: Decision;
  has_patch: boolean;
  has_tests: boolean;
}

export interface TierRun {
  model: string;
  tier: string;
  patch_generated: boolean;
  patch_applied: boolean;
  passed: boolean;
  tests_passed: number;
  tests_failed: number;
  tests_errors: number;
  execution_errors: string[];
  latency_s: number;
  steps: number;
  protocol: string;
  token_usage: Record<string, number>;
  candidate_patch: string;
}

export interface Evaluation {
  task_id: string;
  created_at: string;
  protocol: string;
  executed_tiers: string[];
  models: { model: string; runs: TierRun[]; pass_rate: Record<string, number> }[];
  notes: string[];
}

export interface Diagnostics {
  models: {
    model: string;
    task_pass_rate: Record<string, number>;
    test_pass_rate: Record<string, number | null>;
    tier1_to_tier3_delta: number | null;
    sensitivity: string;
  }[];
  notes: string[];
  curve: { model: string; points: { tier: string; pass_rate: number | null }[] }[];
}

export interface EvaluationDetail {
  evaluation: Evaluation;
  diagnostics: Diagnostics | null;
  protocol?: string;
  available_protocols?: string[];
}

export interface LogEntry {
  name: string;
  size: number;
}

export interface CampaignAttempt {
  index: number;
  seed: number;
  task_id: string;
  decision: string;
  gates: Record<string, string>;
  rejection_reasons: string[];
  duration_s: number;
  error: string;
  title: string;
}

export interface CampaignReport {
  campaign_id: string;
  repository: string;
  started_at: string;
  finished_at: string;
  attempts_requested: number;
  target_accepted: number;
  accepted: number;
  rejected: number;
  errors: number;
  attempts: CampaignAttempt[];
  stopped_reason: string;
  pipeline_version: string;
}

export interface AggregateTierPoint {
  mean_pass_rate: number | null;
  run_tasks: number;
}

export interface AggregateModelCurve {
  model: string;
  tiers: Record<string, AggregateTierPoint>;
  delta_tier1_tier3: number | null;
  tasks: { task_id: string; pass_rate: Record<string, number> }[];
}

export interface AggregateCurve {
  protocol: string;
  task_count: number;
  task_ids: string[];
  models: AggregateModelCurve[];
  notes: string[];
}

export interface Account {
  id: string;
  email: string;
  name: string;
  owner: string;
  created_at: string;
  is_admin: boolean;
  has_password: boolean;
  key_count: number;
}

export interface ApiKeyRecord {
  id: string;
  prefix: string;
  label: string;
  created_at: string;
}

export interface Me {
  account: Account;
  counts: Record<string, number>;
  owner: string;
  method: string;
}

/** A background job (core/jobs.py). The dashboard polls GET /api/jobs/{id}. */
export type JobStatus = "queued" | "running" | "succeeded" | "failed";

export interface JobSnapshot {
  job_id: string;
  kind: string;
  owner: string;
  status: JobStatus;
  stage: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  elapsed_s: number;
  result: Record<string, unknown> | null;
  error: string | null;
  log_tail: string;
}

export interface JobSubmitted {
  job_id: string;
  kind: string;
  status: JobStatus;
}
