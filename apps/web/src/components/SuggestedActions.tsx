import { useState, useEffect } from 'react'
import { getSuggestions } from '../api/client'
import type { Insight } from '../types'

interface SuggestedAction {
  text: string
  type: string
  estimated_time: string
  icon: string
}

interface SuggestedActionsProps {
  insight: Insight
  onActionClick: (question: string) => void
}

export default function SuggestedActions({ insight, onActionClick }: SuggestedActionsProps) {
  const [suggestions, setSuggestions] = useState<SuggestedAction[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!insight) return

    const fetchSuggestions = async () => {
      setLoading(true)
      setError(null)
      try {
        const response = await getSuggestions(insight, insight.item_id)
        setSuggestions(response.suggestions)
      } catch (err) {
        console.error('Failed to fetch suggestions:', err)
        setError('Failed to load suggestions')
      } finally {
        setLoading(false)
      }
    }

    fetchSuggestions()
  }, [insight])

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'analysis':
        return 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
      case 'forecast':
        return 'bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100'
      case 'compare':
        return 'bg-green-50 text-green-700 border-green-200 hover:bg-green-100'
      case 'explore':
        return 'bg-orange-50 text-orange-700 border-orange-200 hover:bg-orange-100'
      default:
        return 'bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100'
    }
  }

  const handleActionClick = (suggestion: SuggestedAction) => {
    onActionClick(suggestion.text)
  }

  if (!insight || (!loading && suggestions.length === 0 && !error)) {
    return null
  }

  return (
    <div className="mt-4 p-4 bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-lg">💡</span>
        <h4 className="font-semibold text-gray-900">Suggested Next Steps</h4>
      </div>
      
      <p className="text-sm text-gray-600 mb-4">
        Based on this insight, you might want to:
      </p>

      {loading && (
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <span>Generating suggestions...</span>
        </div>
      )}

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">
          {error}
        </div>
      )}

      {!loading && !error && suggestions.length > 0 && (
        <div className="space-y-2">
          {suggestions.map((suggestion, idx) => (
            <button
              key={idx}
              onClick={() => handleActionClick(suggestion)}
              className={`w-full text-left p-3 rounded-lg border transition-colors ${getTypeColor(suggestion.type)}`}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-2 flex-1">
                  <span className="text-lg mt-0.5">{suggestion.icon}</span>
                  <div className="flex-1">
                    <p className="font-medium text-sm">{suggestion.text}</p>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-xs opacity-75 capitalize">
                        {suggestion.type}
                      </span>
                      <span className="text-xs opacity-75">
                        {suggestion.estimated_time}
                      </span>
                    </div>
                  </div>
                </div>
                <div className="ml-2 opacity-60">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}

      {!loading && !error && suggestions.length === 0 && (
        <div className="text-sm text-gray-500 text-center py-2">
          No suggestions available for this insight.
        </div>
      )}
    </div>
  )
}
