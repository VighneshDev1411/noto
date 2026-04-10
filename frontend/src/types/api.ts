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

export interface MetricsFeedback {
  signal_breakdown: Record<string, number>;
  total_feedback: number;
  suppressed_patterns: number;
}
