import { useState } from 'react'
import { submitFeedback } from '../api/client'
import type { Insight } from '../types'

interface FeedbackButtonsProps {
  insight: Insight
}

export default function FeedbackButtons({ insight }: FeedbackButtonsProps) {
  const [voted, setVoted] = useState<boolean | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [reason, setReason] = useState('')
  const [comment, setComment] = useState('')
  const [message, setMessage] = useState('')

  const handleThumbsUp = async () => {
    if (voted !== null) return

    setSubmitting(true)
    try {
      const response = await submitFeedback(insight.meta.trace_id, true)
      setVoted(true)
      setMessage(response.message)
      setTimeout(() => setMessage(''), 3000)
    } catch (err) {
      console.error('Failed to submit positive feedback:', err)
      setMessage('Failed to submit feedback')
    } finally {
      setSubmitting(false)
    }
  }

  const handleThumbsDown = () => {
    if (voted !== null) return
    setShowForm(true)
  }

  const handleNegativeFeedback = async () => {
    setSubmitting(true)
    try {
      const response = await submitFeedback(
        insight.meta.trace_id, 
        false, 
        reason || undefined, 
        comment || undefined
      )
      setVoted(false)
      setShowForm(false)
      setMessage(response.message)
      setTimeout(() => setMessage(''), 3000)
    } catch (err) {
      console.error('Failed to submit negative feedback:', err)
      setMessage('Failed to submit feedback')
    } finally {
      setSubmitting(false)
    }
  }

  const handleCancel = () => {
    setShowForm(false)
    setReason('')
    setComment('')
  }

  const reasonOptions = [
    { value: 'incorrect', label: 'Insight was incorrect' },
    { value: 'not_relevant', label: 'Not relevant to my question' },
    { value: 'too_vague', label: 'Too vague / not actionable' },
    { value: 'other', label: 'Other' }
  ]

  return (
    <div className="mt-4 pt-4 border-t border-gray-200">
      {/* Feedback Buttons */}
      {!showForm && (
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-600 font-medium">Was this helpful?</span>
          
          <div className="flex items-center gap-2">
            {message && (
              <span className="text-sm text-green-600 mr-2">{message}</span>
            )}
            
            <button
              onClick={handleThumbsUp}
              disabled={voted !== null || submitting}
              className={`p-2 rounded-lg transition-colors ${
                voted === true
                  ? 'bg-green-100 text-green-600'
                  : voted !== null
                    ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                    : 'bg-gray-100 text-gray-600 hover:bg-green-100 hover:text-green-600'
              }`}
              title="Helpful"
            >
              👍
            </button>
            
            <button
              onClick={handleThumbsDown}
              disabled={voted !== null || submitting}
              className={`p-2 rounded-lg transition-colors ${
                voted === false
                  ? 'bg-red-100 text-red-600'
                  : voted !== null
                    ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                    : 'bg-gray-100 text-gray-600 hover:bg-red-100 hover:text-red-600'
              }`}
              title="Not helpful"
            >
              👎
            </button>
          </div>
        </div>
      )}

      {/* Negative Feedback Form */}
      {showForm && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <h4 className="font-medium text-red-900 text-sm mb-3">
            What went wrong?
          </h4>
          
          <div className="space-y-3">
            {/* Reason Selection */}
            <div>
              <div className="space-y-2">
                {reasonOptions.map((option) => (
                  <label key={option.value} className="flex items-center gap-2 text-sm">
                    <input
                      type="radio"
                      name="reason"
                      value={option.value}
                      checked={reason === option.value}
                      onChange={(e) => setReason(e.target.value)}
                      className="text-red-600 focus:ring-red-500"
                    />
                    <span className="text-red-800">{option.label}</span>
                  </label>
                ))}
              </div>
            </div>
            
            {/* Comment Box */}
            <div>
              <label htmlFor="feedback-comment" className="block text-sm font-medium text-red-800 mb-1">
                Additional comments (optional):
              </label>
              <textarea
                id="feedback-comment"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Tell us more about the issue..."
                className="w-full px-3 py-2 border border-red-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500 resize-none text-red-900 bg-white"
                rows={2}
              />
            </div>
            
            {/* Action Buttons */}
            <div className="flex gap-2 pt-2">
              <button
                onClick={handleNegativeFeedback}
                disabled={submitting}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors text-sm"
              >
                {submitting ? 'Submitting...' : 'Submit Feedback'}
              </button>
              <button
                onClick={handleCancel}
                disabled={submitting}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
