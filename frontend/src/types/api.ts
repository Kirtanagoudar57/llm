export type ComplexityLevel = "LOW" | "MEDIUM" | "HIGH";
export type ModelTier = "LOW" | "MEDIUM" | "HIGH";
export type NavSection = "chat" | "analytics" | "memory";
export type AnalyticsRange = "today" | "7d" | "30d" | "all";

export interface UserProfile {
  id: number;
  full_name: string;
  username: string;
  email: string;
  created_at?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  ollama: {
    online: boolean;
    model_present?: boolean;
    available_models?: string[];
    error?: string | null;
  };
  groq: {
    configured: boolean;
    classifier_model?: string;
    medium_model?: string;
    high_model?: string;
    error?: string | null;
  };
}

export interface ClassificationResult {
  complexity: ComplexityLevel;
  reasoning_requirements: string[];
  recommended_tier: ModelTier;
  recommended_model: string;
  confidence: number;
  explanation: string;
}

export interface RoutingInfo {
  selected_model: string;
  actual_model_used: string;
  provider: string;
  fallback_occurred: boolean;
  fallback_reason?: string | null;
}

export interface TokenBreakdown {
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
}

export interface MemoryMetrics {
  original_conversation_tokens: number;
  optimized_context_tokens: number;
  tokens_saved: number;
  token_reduction_percentage: number;
  summarization_latency: number;
  summarizer_input_tokens: number;
  summarizer_output_tokens: number;
  summarization_cost: number;
  summarization_triggered: boolean;
}

export interface CostAnalysis {
  adaptive_cost: number;
  baseline_cost: number;
  savings_amount: number;
  savings_percentage: number;
  summarization_cost: number;
  currency: string;
  notes?: string | null;
}

export interface MetricsData {
  classification_latency: number;
  generation_latency: number;
  total_latency: number;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  classifier_tokens?: TokenBreakdown | null;
  generation_tokens?: TokenBreakdown | null;
  cost_analysis: CostAnalysis;
  memory_metrics?: MemoryMetrics | null;
}

export interface ChatResponse {
  prompt: string;
  conversation_id: string;
  conversation_summary?: string | null;
  classification: ClassificationResult;
  routing: RoutingInfo;
  result: {
    response: string;
  };
  metrics: MetricsData;
  status: string;
}

export interface ConversationSummaryItem {
  conversation_id: string;
  title: string;
  message_count: number;
  created_at?: string;
  updated_at?: string;
}

export interface StoredMessageMetadata {
  prompt?: string;
  classification?: ClassificationResult;
  routing?: RoutingInfo;
  metrics?: MetricsData;
}

export interface ConversationMessageItem {
  id: number;
  role: "user" | "assistant";
  content: string;
  token_count: number;
  metadata?: StoredMessageMetadata | null;
  created_at?: string;
}

export interface ConversationHistoryResponse {
  conversation_id: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  summary?: string | null;
  messages_summarized: number;
  last_response_metadata?: StoredMessageMetadata | null;
  messages: ConversationMessageItem[];
}

export interface AnalyticsTrendPoint {
  date: string;
  requests: number;
  adaptive_cost: number;
  baseline_cost: number;
  savings_amount: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  avg_latency: number;
}

export interface AnalyticsModelBreakdown {
  model: string;
  provider: string;
  requests: number;
  adaptive_cost: number;
  total_tokens: number;
  avg_generation_latency: number;
}

export interface AnalyticsComplexityDistribution {
  tier: string;
  count: number;
  percentage: number;
}

export interface AnalyticsRecentRequest {
  id: number;
  conversation_id: string;
  complexity: string;
  actual_model_used: string;
  provider: string;
  fallback_occurred: boolean;
  classification_latency: number;
  generation_latency: number;
  total_latency: number;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  adaptive_cost: number;
  baseline_cost: number;
  savings_amount: number;
  created_at: string;
}

export interface AnalyticsResponse {
  range: AnalyticsRange;
  total_requests: number;
  cost_summary: {
    adaptive_cost: number | null;
    baseline_cost: number | null;
    savings_amount: number | null;
    savings_percentage: number | null;
    summarization_cost: number | null;
  };
  performance_summary: {
    avg_classification_latency: number | null;
    avg_generation_latency: number | null;
    avg_total_latency: number | null;
    total_input_tokens: number | null;
    total_output_tokens: number | null;
    total_tokens: number | null;
  };
  trends: AnalyticsTrendPoint[];
  model_breakdown: AnalyticsModelBreakdown[];
  complexity_distribution: AnalyticsComplexityDistribution[];
  recent_requests: AnalyticsRecentRequest[];
}

export interface MemoryAnalyticsResponse {
  conversation_id: string;
  total_messages: number;
  window_size: number;
  threshold_messages: number;
  full_history_tokens: number | null;
  compressed_context_tokens: number | null;
  tokens_saved: number | null;
  context_reduction_percentage: number | null;
  messages_summarized: number;
  summarizer_model: string;
  summarization_latency: number | null;
  summarizer_input_tokens: number | null;
  summarizer_output_tokens: number | null;
  summarization_cost: number | null;
  summary: string | null;
  summary_updated_at: string | null;
  memory_status: "Empty" | "Window Active" | "Summarized";
}
