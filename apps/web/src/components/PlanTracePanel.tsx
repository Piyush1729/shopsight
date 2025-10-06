import { useState, useEffect } from 'react'
import { getRecentOperations } from '../api/client'
import type { Plan, PlanStep } from '../types'

interface TraceEntry {
  id: string
  operation: string
  duration_ms: number
  provider?: string
  timestamp: string
}

interface PlanTracePanelProps {
  plan?: Plan | null
  insight?: {
    meta?: {
      provider: string
      model: string
      duration_ms: number
      trace_id: string
    }
  } | null
}

export default function PlanTracePanel({ plan, insight }: PlanTracePanelProps) {
  const [traces, setTraces] = useState<TraceEntry[]>([])

  useEffect(() => {
    // Fetch recent operations from server
    const fetchOperations = async () => {
      try {
        const response = await getRecentOperations(10)
        const serverTraces: TraceEntry[] = response.operations.map(op => ({
          id: op.id,
          operation: op.tool,
          duration_ms: op.duration_ms,
          provider: op.provider || undefined,
          timestamp: op.ts
        }))
        setTraces(serverTraces)
      } catch (error) {
        console.error('Failed to fetch recent operations:', error)
        // Fallback to client-side tracking
        if (insight?.meta) {
          const newTrace: TraceEntry = {
            id: insight.meta.trace_id,
            operation: 'summarize_insight',
            duration_ms: insight.meta.duration_ms,
            provider: insight.meta.provider,
            timestamp: new Date().toISOString()
          }
          setTraces((prev) => [newTrace, ...prev].slice(0, 10))
        }
      }
    }

    fetchOperations()
  }, [insight])

  const getStepStatusColor = (status: PlanStep['status']) => {
    switch (status) {
      case 'completed':
        return 'text-green-600 bg-green-50 border-green-200'
      case 'in_progress':
        return 'text-blue-600 bg-blue-50 border-blue-200'
      case 'failed':
        return 'text-red-600 bg-red-50 border-red-200'
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200'
    }
  }

  const getStepIcon = (status: PlanStep['status']) => {
    switch (status) {
      case 'completed':
        return '✅'
      case 'in_progress':
        return '⏳'
      case 'failed':
        return '❌'
      default:
        return '⏸️'
    }
  }

  const formatDuration = (ms?: number) => {
    if (!ms) return 'N/A'
    return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-6 sticky top-6">
      <h3 className="text-xl font-semibold text-gray-900 mb-4">Plan & Trace</h3>
      
      {/* Plan Display */}
      {plan && (
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-sm font-medium text-gray-700">Execution Plan</span>
            <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
              plan.flow_type === 'forecast' 
                ? 'bg-purple-100 text-purple-700' 
                : 'bg-blue-100 text-blue-700'
            }`}>
              {plan.flow_type}
            </span>
            <span className="text-xs text-gray-500 font-mono">#{plan.trace_id}</span>
          </div>
          
          <div className="bg-gray-50 rounded-lg p-3 mb-3">
            <p className="text-sm text-gray-600 italic">"{plan.question}"</p>
          </div>
          
          <div className="space-y-2">
            {plan.steps.map((step, index) => (
              <div
                key={step.id}
                className={`p-3 rounded border ${getStepStatusColor(step.status)}`}
              >
                <div className="flex items-center gap-3 mb-2">
                  <span className="text-sm">{getStepIcon(step.status)}</span>
                  <div className="flex-1">
                    <div className="text-sm font-mono font-medium">{step.name}</div>
                    <div className="text-xs text-gray-500">{step.description}</div>
                  </div>
                  <span className="text-xs font-mono text-gray-400">#{index + 1}</span>
                </div>
                
                {/* Step Trace Information */}
                {step.trace && (
                  <div className="ml-6 text-xs space-y-1">
                    {step.trace.args_summary && (
                      <div className="text-gray-600">
                        <span className="font-medium">Args:</span> {step.trace.args_summary}
                      </div>
                    )}
                    {step.trace.output_summary && (
                      <div className="text-gray-600">
                        <span className="font-medium">Output:</span> {step.trace.output_summary}
                      </div>
                    )}
                    {step.trace.duration_ms && (
                      <div className="text-gray-500">
                        <span className="font-medium">Duration:</span> {formatDuration(step.trace.duration_ms)}
                      </div>
                    )}
                    {step.trace.error && (
                      <div className="text-red-600">
                        <span className="font-medium">Error:</span> {step.trace.error}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
      
      {traces.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <div className="text-4xl mb-2">🔍</div>
          <p className="text-sm">
            Trace entries will appear here as you generate insights
          </p>
          <div className="mt-6 text-xs text-left bg-gray-50 rounded p-4 space-y-2">
            <div className="font-mono text-gray-600">// Trace Features:</div>
            <div className="font-mono text-gray-600">// - Operation timings</div>
            <div className="font-mono text-gray-600">// - Provider used</div>
            <div className="font-mono text-gray-600">// - Request trace IDs</div>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="text-xs text-gray-600 mb-3">
            Recent operations (last 10)
          </div>
          {traces.map((trace) => (
            <div
              key={trace.id}
              className="bg-gray-50 border border-gray-200 rounded-lg p-3 text-sm"
            >
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-primary-600 font-mono font-semibold">
                    {trace.operation}
                  </span>
                  {trace.provider && (
                    <span
                      className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium ${
                        trace.provider === 'ollama'
                          ? 'bg-purple-100 text-purple-700'
                          : trace.provider === 'local-fallback'
                            ? 'bg-blue-100 text-blue-700'
                            : 'bg-gray-200 text-gray-700'
                      }`}
                    >
                      {trace.provider}
                    </span>
                  )}
                </div>
                <span
                  className={`font-mono text-xs font-semibold ${
                    trace.duration_ms < 1000
                      ? 'text-green-600'
                      : trace.duration_ms < 3000
                        ? 'text-yellow-600'
                        : 'text-red-600'
                  }`}
                >
                  {trace.duration_ms}ms
                </span>
              </div>
              <div className="flex items-center justify-between text-xs text-gray-500">
                <span className="font-mono">ID: {trace.id}</span>
                <span>{new Date(trace.timestamp).toLocaleTimeString()}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}