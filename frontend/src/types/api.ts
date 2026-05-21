export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface ReviewCommentResponse {
  id: string;
  file_path: string;
  line_number: number;
  severity: string;
  category: string;
  body: string;
  confidence_score: number | null;
  created_at: string;
}

export interface ReviewResponse {
  id: string;
  pr_number: number;
  summary: string | null;
  status: string;
  cost_usd: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  duration_ms: number | null;
  original_finding_count: number | null;
  filtered_finding_count: number | null;
  comments: ReviewCommentResponse[];
  created_at: string;
}

export interface RepositoryResponse {
  id: string;
  github_owner: string;
  github_repo: string;
  is_active: boolean;
  webhook_registered: boolean;
  created_at: string;
}

export interface RepositoryCreate {
  github_owner: string;
  github_repo: string;
}

export interface MetricsOverview {
  total_reviews: number;
  avg_cost_usd: number | null;
  avg_duration_ms: number | null;
  total_findings: number;
  status_breakdown: Record<string, number>;
}

export interface TrendPoint {
  date: string;
  count: number;
  cost?: number;
}

export interface MetricsTrends {
  reviews_per_day: TrendPoint[];
  findings_per_day: TrendPoint[];
}

export interface RepositoryMetrics {
  repository_id: string;
  github_owner: string;
  github_repo: string;
  review_count: number;
  avg_cost_usd: number | null;
  total_findings: number;
  last_review_at: string | null;
}

export interface ApplyFixResponse {
  commit_sha: string;
  status: string;
}

export interface DiffLine {
  type: string;
  content: string;
  old_line: number | null;
  new_line: number | null;
}

export interface DiffHunk {
  old_start: number;
  new_start: number;
  lines: DiffLine[];
}

export interface DiffFileData {
  path: string;
  status: string;
  hunks: DiffHunk[];
  findings: ReviewCommentResponse[];
}

export interface ReviewDiffResponse {
  files: DiffFileData[];
}

export interface MetricsFeedback {
  signal_breakdown: Record<string, number>;
  total_feedback: number;
  suppressed_patterns: number;
}

export interface CategoryAccuracy {
  category: string;
  accepted: number;
  false_positive: number;
  total: number;
  acceptance_rate: number;
}

export interface AccuracyPoint {
  week_start: string;
  acceptance_rate: number;
  total_feedback: number;
}

export interface FalsePositivePattern {
  pattern_text: string;
  count: number;
  category: string;
}

export interface AccuracyMetrics {
  overall_acceptance_rate: number;
  overall_false_positive_rate: number;
  by_category: CategoryAccuracy[];
  trend: AccuracyPoint[];
  top_false_positive_patterns: FalsePositivePattern[];
}

export interface SpanDTO {
  id: string;
  node_name: string;
  started_at: string;
  duration_ms: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  status: "ok" | "error";
  error_message: string | null;
  input_payload: Record<string, unknown> | null;
  output_payload: Record<string, unknown> | null;
  attributes: Record<string, unknown> | null;
}

export interface TraceResponse {
  review_id: string;
  total_duration_ms: number;
  total_cost_usd: number;
  total_input_tokens: number;
  total_output_tokens: number;
  spans: SpanDTO[];
}

export interface FindingChange {
  status: "kept" | "added" | "dropped";
  file_path: string;
  line_number: number;
  severity: string;
  category: string;
  body: string;
}

export interface ReplayResponse {
  replay_review_id: string;
  original_finding_count: number;
  new_finding_count: number;
  kept: number;
  added: number;
  dropped: number;
  cost_usd: number;
  duration_ms: number;
  changes: FindingChange[];
}

export interface AutoFixResponse {
  id: string;
  review_id: string;
  status: string;
  fix_pr_number: number | null;
  fix_pr_url: string | null;
  findings_count: number;
  applied_count: number;
  error_message: string | null;
  created_at: string;
}
