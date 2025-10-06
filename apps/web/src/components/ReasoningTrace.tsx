import { useState } from 'react'
import type { ReasoningStep } from '../types'

interface ReasoningTraceProps {
  steps: ReasoningStep[]
}

export default function ReasoningTrace({ steps }: ReasoningTraceProps) {
  const [isExpanded, setIsExpanded] = useState(false)
  const [copiedStep, setCopiedStep] = useState<number | null>(null)

  if (!steps || steps.length === 0) {
    return null
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success': return '✓'
      case 'warning': return '⚠️'
      case 'error': return '✗'
      default: return '•'
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'success': return 'text-green-600'
      case 'warning': return 'text-yellow-600'
      case 'error': return 'text-red-600'
      default: return 'text-gray-600'
    }
  }

  const getConfidenceColor = (confidence: string) => {
    switch (confidence) {
      case 'high': return 'text-green-700 bg-green-100'
      case 'medium': return 'text-yellow-700 bg-yellow-100'
      case 'low': return 'text-red-700 bg-red-100'
      default: return 'text-gray-700 bg-gray-100'
    }
  }

  const copyTraceAsJson = async () => {
    try {
      const traceJson = JSON.stringify(steps, null, 2)
      await navigator.clipboard.writeText(traceJson)
      setCopiedStep(-1) // Special value for full trace
      setTimeout(() => setCopiedStep(null), 2000)
    } catch (err) {
      console.error('Failed to copy trace:', err)
    }
  }

  const copyStep = async (step: ReasoningStep) => {
    try {
      const stepJson = JSON.stringify(step, null, 2)
      await navigator.clipboard.writeText(stepJson)
      setCopiedStep(step.step_num)
      setTimeout(() => setCopiedStep(null), 2000)
    } catch (err) {
      console.error('Failed to copy step:', err)
    }
  }

  return (
    <div className="mt-4 border border-gray-200 rounded-lg">
      {/* Header */}
      <div className="flex items-center justify-between p-3 bg-gray-50 border-b border-gray-200">
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="flex items-center gap-2 text-sm font-medium text-gray-700 hover:text-gray-900 transition-colors"
        >
          <span className={`transform transition-transform ${isExpanded ? 'rotate-90' : ''}`}>
            ▶
          </span>
          🧠 View Reasoning ({steps.length} steps)
        </button>
        
        {isExpanded && (
          <button
            onClick={copyTraceAsJson}
            className="flex items-center gap-1 px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300 transition-colors"
          >
            {copiedStep === -1 ? '✓ Copied' : '📋 Copy JSON'}
          </button>
        )}
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="p-4 space-y-4">
          {steps.map((step, idx) => (
            <div key={step.step_num} className="border border-gray-100 rounded-lg p-3 bg-gray-50">
              {/* Step Header */}
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className={`text-lg ${getStatusColor(step.status)}`}>
                    {getStatusIcon(step.status)}
                  </span>
                  <div>
                    <h4 className="font-medium text-gray-900">
                      Step {step.step_num}: {step.action}
                    </h4>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-xs text-gray-600">
                        {step.duration_ms}ms
                      </span>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${getConfidenceColor(step.confidence)}`}>
                        {step.confidence}
                      </span>
                    </div>
                  </div>
                </div>
                
                <button
                  onClick={() => copyStep(step)}
                  className="text-xs px-2 py-1 bg-white border border-gray-200 rounded hover:bg-gray-50 transition-colors"
                >
                  {copiedStep === step.step_num ? '✓' : '📋'}
                </button>
              </div>

              {/* Step Details */}
              <div className="space-y-2 text-sm">
                <div>
                  <span className="font-medium text-gray-700">Details:</span>
                  <p className="text-gray-600 mt-1">{step.details}</p>
                </div>
                
                {step.data_summary && (
                  <div>
                    <span className="font-medium text-gray-700">Data:</span>
                    <p className="text-gray-600 mt-1 font-mono text-xs bg-white p-2 rounded border">
                      {step.data_summary}
                    </p>
                  </div>
                )}
              </div>

              {/* Progress indicator */}
              {idx < steps.length - 1 && (
                <div className="flex justify-center mt-3">
                  <div className="w-px h-4 bg-gray-300"></div>
                </div>
              )}
            </div>
          ))}

          {/* Summary */}
          <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-4">
                <span className="font-medium text-blue-900">
                  Total Steps: {steps.length}
                </span>
                <span className="text-blue-700">
                  Total Time: {steps.reduce((sum, step) => sum + step.duration_ms, 0)}ms
                </span>
              </div>
              
              <div className="flex items-center gap-2">
                {['success', 'warning', 'error'].map(status => {
                  const count = steps.filter(s => s.status === status).length
                  if (count === 0) return null
                  
                  return (
                    <span key={status} className={`text-xs px-2 py-1 rounded ${getStatusColor(status)} bg-white`}>
                      {getStatusIcon(status)} {count}
                    </span>
                  )
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
