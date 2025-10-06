import { useState, useEffect } from 'react'
import { getFeedbackAnalytics } from '../api/client'

interface FeedbackAnalytics {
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
}

export default function FeedbackDashboard() {
  const [analytics, setAnalytics] = useState<FeedbackAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchAnalytics = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await getFeedbackAnalytics()
        setAnalytics(data)
      } catch (err) {
        console.error('Failed to fetch feedback analytics:', err)
        setError('Failed to load feedback analytics')
      } finally {
        setLoading(false)
      }
    }

    fetchAnalytics()
  }, [])

  const formatPercentage = (value: number) => `${Math.round(value * 100)}%`

  const getHealthColor = (rate: number) => {
    if (rate >= 0.8) return 'text-green-600'
    if (rate >= 0.7) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getHealthBg = (rate: number) => {
    if (rate >= 0.8) return 'bg-green-100 border-green-200'
    if (rate >= 0.7) return 'bg-yellow-100 border-yellow-200'
    return 'bg-red-100 border-red-200'
  }

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <div className="animate-pulse space-y-6">
          <div className="h-8 bg-gray-200 rounded w-64"></div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (error || !analytics) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <div className="bg-red-50 border border-red-200 rounded-lg p-8 text-center">
          <div className="text-5xl mb-4">⚠️</div>
          <h3 className="text-xl font-semibold text-red-900 mb-2">
            Failed to Load Analytics
          </h3>
          <p className="text-red-700">{error || 'Unknown error occurred'}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Feedback Analytics</h1>
        <p className="text-gray-600 mt-1">Monitor user satisfaction and identify improvement opportunities</p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Overall Health */}
        <div className={`p-6 rounded-lg border ${getHealthBg(analytics.helpful_rate)}`}>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-700">Overall Helpfulness</p>
              <p className={`text-3xl font-bold ${getHealthColor(analytics.helpful_rate)}`}>
                {formatPercentage(analytics.helpful_rate)}
              </p>
              <p className="text-sm text-gray-600">Target: ≥70%</p>
            </div>
            <div className="text-4xl">
              {analytics.helpful_rate >= 0.8 ? '😊' : analytics.helpful_rate >= 0.7 ? '😐' : '😞'}
            </div>
          </div>
        </div>

        {/* Total Feedback */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-700">Total Feedback</p>
              <p className="text-3xl font-bold text-gray-900">{analytics.total_feedback}</p>
              <p className="text-sm text-gray-600">All time</p>
            </div>
            <div className="text-4xl">📊</div>
          </div>
        </div>

        {/* Top Issue */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-700">Top Issue</p>
              <p className="text-lg font-bold text-gray-900">
                {analytics.top_negative_reasons[0]?.reason.replace('_', ' ') || 'None'}
              </p>
              <p className="text-sm text-gray-600">
                {analytics.top_negative_reasons[0]?.percentage.toFixed(1)}% of negative feedback
              </p>
            </div>
            <div className="text-4xl">🔍</div>
          </div>
        </div>
      </div>

      {/* Breakdown by Category */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* By Flow Type */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">By Flow Type</h3>
          <div className="space-y-3">
            {Object.entries(analytics.by_flow_type).map(([type, rate]) => (
              <div key={type} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700 capitalize">{type}</span>
                <div className="flex items-center gap-2">
                  <div className="w-20 bg-gray-200 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${rate >= 0.8 ? 'bg-green-500' : rate >= 0.7 ? 'bg-yellow-500' : 'bg-red-500'}`}
                      style={{ width: `${rate * 100}%` }}
                    />
                  </div>
                  <span className={`text-sm font-medium ${getHealthColor(rate)}`}>
                    {formatPercentage(rate)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* By Provider */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">By Provider</h3>
          <div className="space-y-3">
            {Object.entries(analytics.by_provider).map(([provider, rate]) => (
              <div key={provider} className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">{provider}</span>
                <div className="flex items-center gap-2">
                  <div className="w-20 bg-gray-200 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${rate >= 0.8 ? 'bg-green-500' : rate >= 0.7 ? 'bg-yellow-500' : 'bg-red-500'}`}
                      style={{ width: `${rate * 100}%` }}
                    />
                  </div>
                  <span className={`text-sm font-medium ${getHealthColor(rate)}`}>
                    {formatPercentage(rate)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Issues and Comments */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Issues */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Top Issues</h3>
          <div className="space-y-3">
            {analytics.top_negative_reasons.slice(0, 5).map((item, idx) => (
              <div key={idx} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div>
                  <p className="text-sm font-medium text-gray-900 capitalize">
                    {item.reason.replace('_', ' ')}
                  </p>
                  <p className="text-xs text-gray-600">{item.count} reports</p>
                </div>
                <span className="text-sm font-medium text-red-600">
                  {item.percentage.toFixed(1)}%
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Comments */}
        <div className="bg-white p-6 rounded-lg border border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Comments</h3>
          <div className="space-y-3 max-h-64 overflow-y-auto">
            {analytics.recent_comments.slice(0, 10).map((item, idx) => (
              <div key={idx} className="p-3 bg-red-50 border border-red-200 rounded-lg">
                <div className="flex items-start justify-between mb-2">
                  <span className="text-xs font-mono text-gray-600">{item.trace_id}</span>
                  <span className="text-xs text-gray-500">
                    {new Date(item.timestamp).toLocaleDateString()}
                  </span>
                </div>
                {item.reason && (
                  <p className="text-sm font-medium text-red-800 capitalize mb-1">
                    {item.reason.replace('_', ' ')}
                  </p>
                )}
                {item.comment && (
                  <p className="text-sm text-red-700">{item.comment}</p>
                )}
              </div>
            ))}
            
            {analytics.recent_comments.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                <div className="text-4xl mb-2">💬</div>
                <p className="text-sm">No recent comments</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Trend Chart (Simple) */}
      <div className="bg-white p-6 rounded-lg border border-gray-200">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Helpfulness Trend</h3>
        <div className="space-y-2">
          {analytics.trend_data.map((point, idx) => (
            <div key={idx} className="flex items-center gap-4">
              <span className="text-sm text-gray-600 w-20">{point.date}</span>
              <div className="flex-1 bg-gray-200 rounded-full h-4 relative">
                <div 
                  className={`h-4 rounded-full ${getHealthColor(point.helpful_rate).replace('text-', 'bg-').replace('-600', '-500')}`}
                  style={{ width: `${point.helpful_rate * 100}%` }}
                />
                <span className="absolute inset-0 flex items-center justify-center text-xs font-medium text-white">
                  {formatPercentage(point.helpful_rate)}
                </span>
              </div>
              <span className="text-sm text-gray-600 w-16">{point.total_feedback} votes</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
