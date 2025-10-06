import { useState } from 'react'
import type { ConfidenceBreakdown } from '../types'

interface ConfidenceScoreProps {
  confidence?: ConfidenceBreakdown
}

export default function ConfidenceScore({ confidence }: ConfidenceScoreProps) {
  const [isExpanded, setIsExpanded] = useState(false)

  if (!confidence) {
    return null
  }

  const getConfidenceLevel = (score: number): { label: string; color: string; bgColor: string } => {
    if (score >= 0.8) {
      return { label: 'High', color: 'text-green-800', bgColor: 'bg-green-100 border-green-200' }
    } else if (score >= 0.5) {
      return { label: 'Medium', color: 'text-yellow-800', bgColor: 'bg-yellow-100 border-yellow-200' }
    } else {
      return { label: 'Low', color: 'text-red-800', bgColor: 'bg-red-100 border-red-200' }
    }
  }

  const overall = getConfidenceLevel(confidence.overall)

  const renderProgressBar = (score: number, color: string) => (
    <div className="w-full bg-gray-200 rounded-full h-2">
      <div 
        className={`h-2 rounded-full transition-all duration-300 ${color}`}
        style={{ width: `${score * 100}%` }}
      />
    </div>
  )

  const renderDimension = (
    name: string,
    dimension: typeof confidence.data_quality,
    weight: number,
    icon: string
  ) => {
    const level = getConfidenceLevel(dimension.score)
    
    return (
      <div className="border border-gray-200 rounded-lg p-3 bg-gray-50">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <span className="text-lg">{icon}</span>
            <div>
              <h4 className="font-medium text-gray-900">{name}</h4>
              <p className="text-xs text-gray-600">{Math.round(weight * 100)}% weight</p>
            </div>
          </div>
          <div className="text-right">
            <div className={`text-sm font-medium ${level.color}`}>
              {Math.round(dimension.score * 100)}%
            </div>
            <div className={`text-xs px-2 py-0.5 rounded ${level.bgColor} ${level.color}`}>
              {level.label}
            </div>
          </div>
        </div>
        
        <div className="mb-2">
          {renderProgressBar(dimension.score, level.color.replace('text-', 'bg-').replace('-800', '-500'))}
        </div>
        
        <p className="text-xs text-gray-600 mb-2">{dimension.explanation}</p>
        
        <div className="space-y-1">
          {dimension.factors.map((factor, idx) => (
            <div key={idx} className="flex items-start gap-1 text-xs text-gray-700">
              <span className="text-gray-400 mt-0.5">•</span>
              <span>{factor}</span>
            </div>
          ))}
        </div>
      </div>
    )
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
          📊 Confidence Score
        </button>
        
        <div className="flex items-center gap-3">
          {/* Overall confidence gauge */}
          <div className="flex items-center gap-2">
            <div className="w-16 bg-gray-200 rounded-full h-2">
              <div 
                className={`h-2 rounded-full transition-all duration-300 ${
                  confidence.overall >= 0.8 ? 'bg-green-500' :
                  confidence.overall >= 0.5 ? 'bg-yellow-500' : 'bg-red-500'
                }`}
                style={{ width: `${confidence.overall * 100}%` }}
              />
            </div>
            <span className="text-sm font-medium text-gray-900">
              {Math.round(confidence.overall * 100)}%
            </span>
          </div>
          
          <div className={`px-2 py-1 rounded text-xs font-medium border ${overall.bgColor} ${overall.color}`}>
            {overall.label}
          </div>
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="p-4 space-y-4">
          <div className="text-sm text-gray-600 mb-4">
            Multi-dimensional confidence analysis based on data quality, pattern strength, and model certainty.
          </div>
          
          <div className="grid gap-4">
            {renderDimension(
              "Data Quality",
              confidence.data_quality,
              confidence.weights.data_quality,
              "📊"
            )}
            
            {renderDimension(
              "Pattern Strength", 
              confidence.pattern_strength,
              confidence.weights.pattern_strength,
              "📈"
            )}
            
            {renderDimension(
              "Model Certainty",
              confidence.model_certainty,
              confidence.weights.model_certainty,
              "🤖"
            )}
          </div>
          
          {/* Overall calculation */}
          <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <h4 className="font-medium text-blue-900 text-sm mb-2">Overall Calculation</h4>
            <div className="text-xs text-blue-800 space-y-1">
              <div>
                Data Quality: {Math.round(confidence.data_quality.score * 100)}% × {Math.round(confidence.weights.data_quality * 100)}% = {Math.round(confidence.data_quality.score * confidence.weights.data_quality * 100)}%
              </div>
              <div>
                Pattern Strength: {Math.round(confidence.pattern_strength.score * 100)}% × {Math.round(confidence.weights.pattern_strength * 100)}% = {Math.round(confidence.pattern_strength.score * confidence.weights.pattern_strength * 100)}%
              </div>
              <div>
                Model Certainty: {Math.round(confidence.model_certainty.score * 100)}% × {Math.round(confidence.weights.model_certainty * 100)}% = {Math.round(confidence.model_certainty.score * confidence.weights.model_certainty * 100)}%
              </div>
              <div className="border-t border-blue-300 pt-1 font-medium">
                Total: {Math.round(confidence.overall * 100)}%
              </div>
            </div>
          </div>
          
          {/* Confidence thresholds */}
          <div className="mt-4 p-3 bg-gray-50 border border-gray-200 rounded-lg">
            <h4 className="font-medium text-gray-900 text-sm mb-2">Confidence Levels</h4>
            <div className="grid grid-cols-3 gap-3 text-xs">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-green-500 rounded"></div>
                <span>High (≥80%)</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-yellow-500 rounded"></div>
                <span>Medium (50-79%)</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-red-500 rounded"></div>
                <span>Low (&lt;50%)</span>
              </div>
            </div>
            
            {confidence.overall < 0.5 && (
              <div className="mt-2 p-2 bg-red-100 border border-red-200 rounded text-red-800 text-xs">
                <strong>⚠️ Low Confidence:</strong> Manual verification recommended before acting on this insight.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
