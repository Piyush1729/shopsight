import type { Plan, PlanStep } from '../types'

/**
 * Plans the execution flow for a natural language question.
 * Routes between two main flows based on keywords:
 * A) "why did sales dip..." -> query_sales -> compare_periods -> summarize_insight
 * B) "forecast next week..." -> query_sales -> baseline_forecast -> summarize_insight
 */
export function plan_for_question(nl: string): Plan {
  const question = nl.toLowerCase()
  const planId = `plan_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  
  // Simple keyword routing
  const isForecastFlow = question.includes('forecast') || 
                        question.includes('predict') || 
                        question.includes('next') || 
                        question.includes('future') || 
                        question.includes('will') ||
                        question.includes('expect')
  
  // Default to analysis flow if no clear keywords match
  const flowType = isForecastFlow ? 'forecast' : 'analysis'
  
  let steps: PlanStep[]
  
  if (flowType === 'forecast') {
    steps = [
      {
        id: `${planId}_step_1`,
        name: 'query_sales',
        description: 'Fetch historical sales data for the product',
        status: 'pending'
      },
      {
        id: `${planId}_step_2`,
        name: 'baseline_forecast',
        description: 'Generate baseline forecast using historical patterns',
        status: 'pending'
      },
      {
        id: `${planId}_step_3`,
        name: 'summarize_insight',
        description: 'Summarize forecast insights and recommendations',
        status: 'pending'
      }
    ]
  } else {
    steps = [
      {
        id: `${planId}_step_1`,
        name: 'query_sales',
        description: 'Fetch historical sales data for the product',
        status: 'pending'
      },
      {
        id: `${planId}_step_2`,
        name: 'compare_periods',
        description: 'Compare current vs prior periods to identify trends',
        status: 'pending'
      },
      {
        id: `${planId}_step_3`,
        name: 'summarize_insight',
        description: 'Summarize analysis insights and findings',
        status: 'pending'
      }
    ]
  }
  
  return {
    id: planId,
    question: nl,
    flow_type: flowType,
    steps,
    created_at: new Date().toISOString()
  }
}
