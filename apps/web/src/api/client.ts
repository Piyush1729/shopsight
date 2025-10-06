import type { SearchResult, SalesHistory, Insight, InsightRequest, Plan } from '../types'

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || 'http://localhost:8000'

export async function searchProducts(query: string): Promise<SearchResult> {
  const response = await fetch(`${API_BASE_URL}/api/search?q=${encodeURIComponent(query)}`)
  if (!response.ok) {
    throw new Error('Search failed')
  }
  return response.json()
}

export async function getSalesHistory(
  itemId: string,
  windowDays: number = 730
): Promise<SalesHistory> {
  const response = await fetch(
    `${API_BASE_URL}/api/sales?item_id=${itemId}&window_days=${windowDays}`
  )
  if (!response.ok) {
    throw new Error('Failed to fetch sales history')
  }
  return response.json()
}

export async function generateInsight(itemId: string, windowDays: number = 730, question: string = ""): Promise<Insight> {
  const body: InsightRequest = { item_id: itemId, window_days: windowDays, question: question }
  const response = await fetch(`${API_BASE_URL}/api/insight`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    throw new Error('Failed to generate insight')
  }
  return response.json()
}

export async function generatePlan(question: string, itemId: string): Promise<Plan> {
  const body = { question, item_id: itemId }
  const response = await fetch(`${API_BASE_URL}/api/plan/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    throw new Error('Failed to generate plan')
  }
  const result = await response.json()
  return result.plan
}

export async function executePlan(question: string, itemId: string): Promise<Insight> {
  const body = { question, item_id: itemId }
  const response = await fetch(`${API_BASE_URL}/api/insight/execute-plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    throw new Error('Failed to execute plan')
  }
  return response.json()
}

export async function getPlanStatus(traceId: string): Promise<Plan> {
  const response = await fetch(`${API_BASE_URL}/api/plan/status?traceId=${traceId}`)
  if (!response.ok) {
    throw new Error('Failed to get plan status')
  }
  const result = await response.json()
  return result.plan
}

export async function getRecentOperations(limit: number = 10): Promise<{operations: any[], count: number}> {
  const response = await fetch(`${API_BASE_URL}/api/ops?limit=${limit}`)
  if (!response.ok) {
    throw new Error('Failed to get recent operations')
  }
  return response.json()
}

export async function translateToSql(question: string): Promise<{
  sql: string
  explanation: string
  confidence: number
  is_safe: boolean
  warning?: string
}> {
  const response = await fetch(`${API_BASE_URL}/api/sql/translate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!response.ok) {
    throw new Error('Failed to translate to SQL')
  }
  return response.json()
}

export async function executeSql(sql: string): Promise<{
  columns: string[]
  rows: any[][]
  row_count: number
  execution_time_ms: number
  error?: string
}> {
  const response = await fetch(`${API_BASE_URL}/api/sql/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql }),
  })
  if (!response.ok) {
    throw new Error('Failed to execute SQL')
  }
  return response.json()
}

export async function getSuggestions(insight: any, itemId: string): Promise<{
  suggestions: Array<{
    text: string
    type: string
    estimated_time: string
    icon: string
  }>
  count: number
}> {
  const response = await fetch(`${API_BASE_URL}/api/insight/suggestions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ insight, item_id: itemId }),
  })
  if (!response.ok) {
    throw new Error('Failed to get suggestions')
  }
  return response.json()
}

export async function submitFeedback(
  traceId: string, 
  helpful: boolean, 
  reason?: string, 
  comment?: string
): Promise<{
  success: boolean
  message: string
}> {
  const response = await fetch(`${API_BASE_URL}/api/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      trace_id: traceId, 
      helpful, 
      reason, 
      comment 
    }),
  })
  if (!response.ok) {
    throw new Error('Failed to submit feedback')
  }
  return response.json()
}

export async function getFeedbackAnalytics(): Promise<{
  total_feedback: number
  helpful_rate: number
  by_flow_type: Record<string, number>
  by_provider: Record<string, number>
  top_negative_reasons: Array<{
    reason: string
    count: number
    percentage: number
  }>
  recent_comments: Array<{
    timestamp: string
    trace_id: string
    reason?: string
    comment?: string
  }>
  trend_data: Array<{
    date: string
    helpful_rate: number
    total_feedback: number
  }>
}> {
  const response = await fetch(`${API_BASE_URL}/api/feedback/analytics`)
  if (!response.ok) {
    throw new Error('Failed to get feedback analytics')
  }
  return response.json()
}