export interface SearchResultItem {
  item_id: string
  sku: string
  title: string
  category: string
  price: number
}

export interface SearchResult {
  query: string
  results: SearchResultItem[]
  count: number
}

export interface DailySalesPoint {
  date: string
  units: number
  revenue: number
}

export interface SalesHistory {
  item_id: string
  title: string
  category: string
  sku: string
  price: number
  window_days: number
  data: DailySalesPoint[]
  total_units: number
  total_revenue: number
}

export interface InsightRequest {
  item_id: string
  window_days: number
  question: string
}

export interface InsightEval {
  pct_match: boolean
  delta_pp: number
  computed_pct: number
  claimed_pct: number
}

export interface InsightMeta {
  provider: string
  model: string
  duration_ms: number
  trace_id: string
}

export interface ReasoningStep {
  step_num: number
  action: string
  details: string
  duration_ms: number
  confidence: 'high' | 'medium' | 'low'
  status: 'success' | 'warning' | 'error'
  data_summary?: string
}

export interface ConfidenceDimension {
  score: number
  explanation: string
  factors: string[]
}

export interface ConfidenceBreakdown {
  overall: number
  data_quality: ConfidenceDimension
  pattern_strength: ConfidenceDimension
  model_certainty: ConfidenceDimension
  weights: {
    data_quality: number
    pattern_strength: number
    model_certainty: number
  }
}

export interface Insight {
  item_id: string
  window_days: number
  insight: string // Legacy text format
  bullets: string[]
  claimed_pct_change_vs_prior: number
  reason_tags: string[]
  action: string
  reasoning_trace: ReasoningStep[]
  confidence_breakdown?: ConfidenceBreakdown
  eval: InsightEval | null
  meta: InsightMeta
  confidence: string
  model: string
}

export interface PlanStepTrace {
  start_time?: string
  end_time?: string
  duration_ms?: number
  args_summary?: string
  output_summary?: string
  error?: string
}

export interface PlanStep {
  id: string
  name: string
  description: string
  status: 'pending' | 'in_progress' | 'completed' | 'failed'
  trace?: PlanStepTrace
}

export interface Plan {
  id: string
  question: string
  flow_type: 'analysis' | 'forecast'
  steps: PlanStep[]
  created_at: string
  trace_id: string
}