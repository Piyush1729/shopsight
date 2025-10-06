import { useState } from 'react'
import ReasoningTrace from './ReasoningTrace'
import ConfidenceScore from './ConfidenceScore'
import SuggestedActions from './SuggestedActions'
import FeedbackButtons from './FeedbackButtons'
import type { Insight } from '../types'

interface InsightCardProps {
  insight: Insight | null
  loading: boolean
  onGenerate: (question?: string) => void
  error?: string | null
}

export default function InsightCard({ insight, loading, onGenerate, error }: InsightCardProps) {
  const [customQuestion, setCustomQuestion] = useState('')
  const [showCustomInput, setShowCustomInput] = useState(false)

  const handleGenerateWithQuestion = () => {
    if (customQuestion.trim()) {
      onGenerate(customQuestion.trim())
      setCustomQuestion('')
      setShowCustomInput(false)
    } else {
      onGenerate()
    }
  }

  const exampleQuestions = [
    "Why did sales dip in the last quarter?",
    "Forecast next week's sales performance",
    "What caused the sales spike last month?",
    "How are sales trending compared to last year?",
    "Predict sales for the next 30 days"
  ]

  return (
    <div className="mt-6">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-xl font-semibold text-gray-900">AI Insight</h3>
          <p className="text-sm text-gray-600 mt-1">LLM-generated analysis</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowCustomInput(!showCustomInput)}
            disabled={loading}
            className="px-3 py-2 text-sm bg-gray-100 text-gray-800 rounded-lg hover:bg-gray-200 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors border border-gray-300"
          >
            {showCustomInput ? 'Cancel' : 'Ask Question'}
          </button>
          <button
            onClick={handleGenerateWithQuestion}
            disabled={loading}
            className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors"
          >
            {loading ? 'Generating...' : insight ? 'Regenerate' : 'Generate Insight'}
          </button>
        </div>
      </div>

      {/* Custom Question Input */}
      {showCustomInput && (
        <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <div className="mb-3">
            <label htmlFor="custom-question" className="block text-sm font-medium text-gray-700 mb-2">
              Ask a custom question about this product's sales:
            </label>
            <textarea
              id="custom-question"
              value={customQuestion}
              onChange={(e) => setCustomQuestion(e.target.value)}
              placeholder="e.g., Why did sales increase last month?"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 resize-none text-gray-900 bg-white"
              rows={2}
              disabled={loading}
            />
          </div>
          
          {/* Example Questions */}
          <div className="mb-3">
            <p className="text-xs text-gray-600 font-medium mb-2">Example questions:</p>
            <div className="flex flex-wrap gap-2">
              {exampleQuestions.map((example, idx) => (
                <button
                  key={idx}
                  onClick={() => setCustomQuestion(example)}
                  className="text-xs px-2 py-1 bg-white border border-gray-200 rounded hover:bg-gray-50 transition-colors text-gray-800"
                  disabled={loading}
                >
                  {example}
                </button>
              ))}
            </div>
          </div>
          
          <div className="flex gap-2">
            <button
              onClick={handleGenerateWithQuestion}
              disabled={loading || !customQuestion.trim()}
              className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors"
            >
              {loading ? 'Generating...' : 'Ask Question'}
            </button>
            <button
              onClick={() => {
                setCustomQuestion('')
                setShowCustomInput(false)
              }}
              disabled={loading}
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-start gap-2">
            <span className="text-red-600 text-xl">⚠️</span>
            <div className="flex-1">
              <h4 className="font-semibold text-red-900 text-sm mb-1">
                Failed to Generate Insight
              </h4>
              <p className="text-red-800 text-sm mb-3">{error}</p>
              <div className="text-xs text-red-700 space-y-1">
                <p><strong>Troubleshooting steps:</strong></p>
                <ul className="list-disc list-inside space-y-1 ml-2">
                  <li>Make sure the API server is running on http://localhost:8000</li>
                  <li>Check if the database has data by running: <code className="bg-red-100 px-1 rounded">python scripts/smoke_query.py</code></li>
                  <li>Verify both API and Web servers are running with: <code className="bg-red-100 px-1 rounded">.\dev.ps1</code></li>
                  <li>Check browser console for network errors</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {loading && (
        <div className="py-6">
          <div className="flex items-center mb-4 text-primary-600">
            <svg className="animate-spin h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24">
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
            <span className="font-medium">Analyzing sales data...</span>
          </div>
          <div className="space-y-3 animate-pulse">
            <div className="h-4 bg-gray-200 rounded"></div>
            <div className="h-4 bg-gray-200 rounded"></div>
            <div className="h-4 bg-gray-200 rounded w-5/6"></div>
            <div className="h-4 bg-gray-200 rounded w-4/6"></div>
          </div>
        </div>
      )}

      {!loading && !insight && (
        <div className="text-center py-12 text-gray-500">
          <div className="text-5xl mb-3">🤖</div>
          <p className="text-lg font-medium text-gray-700 mb-2">
            AI-Powered Insights
          </p>
          <p className="text-sm text-gray-500">
            Click "Generate Insight" to analyze sales trends and get recommendations
          </p>
        </div>
      )}

      {!loading && insight && (
        <div className="space-y-4">
          {/* Bullets */}
          {insight.bullets && insight.bullets.length > 0 && (
            <div className="space-y-2">
              {insight.bullets.map((bullet, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <span className="text-primary-600 font-bold mt-1">•</span>
                  <p className="text-gray-700 flex-1">{bullet}</p>
                </div>
              ))}
            </div>
          )}

          {/* Action callout */}
          {insight.action && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mt-4">
              <div className="flex items-start gap-2">
                <span className="text-xl">📋</span>
                <div className="flex-1">
                  <p className="font-semibold text-blue-900 text-sm mb-1">
                    Recommended Action
                  </p>
                  <p className="text-blue-800 text-sm">{insight.action}</p>
                </div>
              </div>
            </div>
          )}

          {/* Eval badge */}
          {insight.eval && (
            <div className="flex items-center gap-2 pt-2">
              <span className="text-xs text-gray-600 font-medium">Accuracy Check:</span>
              <div
                className={`inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-medium ${
                  insight.eval.pct_match
                    ? 'bg-green-100 text-green-800 border border-green-200'
                    : 'bg-yellow-100 text-yellow-800 border border-yellow-200'
                }`}
                title={`LLM claimed ${insight.eval.claimed_pct}%, computed ${insight.eval.computed_pct}% (Δ=${insight.eval.delta_pp}pp)`}
              >
                {insight.eval.pct_match ? '✅' : '⚠️'}
                <span>
                  Claimed: {insight.eval.claimed_pct}% | Computed: {insight.eval.computed_pct}%
                </span>
                <span className="text-gray-600">
                  (Δ{insight.eval.delta_pp}pp)
                </span>
              </div>
            </div>
          )}

          {/* Reason tags */}
          {insight.reason_tags && insight.reason_tags.length > 0 && (
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs text-gray-600 font-medium">Tags:</span>
              {insight.reason_tags.map((tag, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-700 border border-gray-200"
                >
                  {tag}
                </span>
              ))}
            </div>
          )}

          {/* Suggested Actions */}
          <SuggestedActions insight={insight} onActionClick={onGenerate} />

          {/* Confidence Score */}
          <ConfidenceScore confidence={insight.confidence_breakdown} />

          {/* Reasoning Trace */}
          <ReasoningTrace steps={insight.reasoning_trace || []} />

          {/* Feedback Buttons */}
          <FeedbackButtons insight={insight} />

          {/* Metadata footer */}
          <div className="flex items-center justify-between pt-4 border-t border-gray-200 text-xs text-gray-500">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2">
                <span>Provider:</span>
                <span
                  className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${
                    insight.meta.provider === 'ollama'
                      ? 'bg-purple-100 text-purple-800 border-purple-200'
                      : insight.meta.provider === 'local-fallback'
                        ? 'bg-blue-100 text-blue-800 border-blue-200'
                        : 'bg-gray-100 text-gray-800 border-gray-200'
                  }`}
                >
                  {insight.meta.provider}
                </span>
              </div>
              <span className="text-gray-300">|</span>
              <span>
                Model: <span className="font-mono">{insight.meta.model}</span>
              </span>
            </div>
            <div className="flex items-center gap-3">
              <span>
                Duration: <span className="font-medium">{insight.meta.duration_ms}ms</span>
              </span>
              <span
                className={`font-medium ${
                  insight.confidence === 'high'
                    ? 'text-green-600'
                    : insight.confidence === 'medium'
                      ? 'text-yellow-600'
                      : insight.confidence === 'low'
                        ? 'text-orange-600'
                        : 'text-gray-600'
                }`}
              >
                {insight.confidence}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}