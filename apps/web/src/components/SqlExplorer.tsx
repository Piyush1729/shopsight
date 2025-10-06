import { useState } from 'react'
import { translateToSql, executeSql } from '../api/client'

interface SqlExplorerProps {
  onError?: (error: string) => void
}

interface SqlResult {
  sql: string
  explanation: string
  confidence: number
  is_safe: boolean
  warning?: string
  results?: {
    columns: string[]
    rows: any[][]
    row_count: number
    execution_time_ms: number
    error?: string
  }
}

export default function SqlExplorer({ onError }: SqlExplorerProps) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [sqlResult, setSqlResult] = useState<SqlResult | null>(null)
  const [showSql, setShowSql] = useState(false)
  const [executing, setExecuting] = useState(false)

  const exampleQuestions = [
    "Show me all products with declining sales in the last 30 days",
    "What are the top 5 products by revenue this month?",
    "Which categories have the highest average daily sales?",
    "Find products with no sales in the last 7 days",
    "Show weekly sales trends for all categories"
  ]

  const handleTranslate = async () => {
    if (!question.trim()) return

    setLoading(true)
    setSqlResult(null)
    try {
      const result = await translateToSql(question.trim())
      setSqlResult(result)
      setShowSql(false)
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to translate question'
      onError?.(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  const handleExecute = async () => {
    if (!sqlResult?.sql || !sqlResult.is_safe) return

    setExecuting(true)
    try {
      const results = await executeSql(sqlResult.sql)
      setSqlResult(prev => prev ? { ...prev, results } : null)
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to execute SQL'
      onError?.(errorMsg)
    } finally {
      setExecuting(false)
    }
  }

  const handleExampleClick = (example: string) => {
    setQuestion(example)
  }

  const formatCellValue = (value: any): string => {
    if (value === null || value === undefined) return 'NULL'
    if (typeof value === 'number') {
      return value.toLocaleString()
    }
    return String(value)
  }

  return (
    <div className="mt-6">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-xl font-semibold text-gray-900 flex items-center gap-2">
            🔍 SQL Explorer
          </h3>
          <p className="text-sm text-gray-600 mt-1">Natural language → SQL queries</p>
        </div>
      </div>

      {/* Question Input */}
      <div className="mb-4">
        <label htmlFor="sql-question" className="block text-sm font-medium text-gray-700 mb-2">
          Ask a question about the data:
        </label>
        <div className="flex gap-2">
          <textarea
            id="sql-question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., Show me products with declining sales..."
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 resize-none text-gray-900 bg-white"
            rows={2}
            disabled={loading}
          />
          <button
            onClick={handleTranslate}
            disabled={loading || !question.trim()}
            className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors whitespace-nowrap"
          >
            {loading ? 'Translating...' : 'Generate SQL'}
          </button>
        </div>
      </div>

      {/* Example Questions */}
      <div className="mb-6">
        <p className="text-xs text-gray-600 font-medium mb-2">Example questions:</p>
        <div className="flex flex-wrap gap-2">
          {exampleQuestions.map((example, idx) => (
            <button
              key={idx}
              onClick={() => handleExampleClick(example)}
              className="text-xs px-3 py-1 bg-gray-50 border border-gray-200 rounded-full hover:bg-gray-100 transition-colors text-gray-700"
              disabled={loading}
            >
              {example}
            </button>
          ))}
        </div>
      </div>

      {/* Loading State */}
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
            <span className="font-medium">Generating SQL query...</span>
          </div>
        </div>
      )}

      {/* SQL Result */}
      {!loading && sqlResult && (
        <div className="space-y-4">
          {/* Explanation */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h4 className="font-semibold text-blue-900 text-sm mb-2">Query Explanation</h4>
            <p className="text-blue-800 text-sm">{sqlResult.explanation}</p>
            
            {/* Confidence and Safety */}
            <div className="flex items-center gap-4 mt-3 text-xs">
              <div className="flex items-center gap-1">
                <span className="text-blue-700 font-medium">Confidence:</span>
                <div className="w-16 bg-blue-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                    style={{ width: `${sqlResult.confidence * 100}%` }}
                  />
                </div>
                <span className="text-blue-700">{Math.round(sqlResult.confidence * 100)}%</span>
              </div>
              
              <div className={`flex items-center gap-1 px-2 py-1 rounded ${
                sqlResult.is_safe 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-red-100 text-red-800'
              }`}>
                {sqlResult.is_safe ? '✅ Safe' : '⚠️ Unsafe'}
              </div>
            </div>

            {sqlResult.warning && (
              <div className="mt-2 p-2 bg-yellow-100 border border-yellow-200 rounded text-yellow-800 text-xs">
                <strong>Warning:</strong> {sqlResult.warning}
              </div>
            )}
          </div>

          {/* SQL Query */}
          <div className="border border-gray-200 rounded-lg">
            <div className="flex items-center justify-between p-3 bg-gray-50 border-b border-gray-200">
              <span className="text-sm font-medium text-gray-700">Generated SQL Query</span>
              <button
                onClick={() => setShowSql(!showSql)}
                className="text-xs px-2 py-1 bg-gray-200 text-gray-700 rounded hover:bg-gray-300 transition-colors"
              >
                {showSql ? 'Hide SQL' : 'Show SQL'}
              </button>
            </div>
            
            {showSql && (
              <div className="p-3">
                <pre className="text-xs bg-gray-900 text-green-400 p-3 rounded overflow-x-auto">
                  <code>{sqlResult.sql}</code>
                </pre>
              </div>
            )}
          </div>

          {/* Execute Button */}
          {sqlResult.is_safe && !sqlResult.results && (
            <div className="flex justify-center">
              <button
                onClick={handleExecute}
                disabled={executing}
                className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors flex items-center gap-2"
              >
                {executing ? (
                  <>
                    <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Executing...
                  </>
                ) : (
                  <>
                    ▶ Run Query
                  </>
                )}
              </button>
            </div>
          )}

          {/* Query Results */}
          {sqlResult.results && (
            <div className="border border-gray-200 rounded-lg">
              <div className="p-3 bg-gray-50 border-b border-gray-200">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700">Query Results</span>
                  <div className="text-xs text-gray-600">
                    {sqlResult.results.row_count} rows • {sqlResult.results.execution_time_ms}ms
                  </div>
                </div>
              </div>
              
              {sqlResult.results.error ? (
                <div className="p-4 bg-red-50 text-red-800 text-sm">
                  <strong>Error:</strong> {sqlResult.results.error}
                </div>
              ) : sqlResult.results.rows.length === 0 ? (
                <div className="p-4 text-gray-500 text-center text-sm">
                  No results found
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-gray-50">
                      <tr>
                        {sqlResult.results.columns.map((col, idx) => (
                          <th key={idx} className="px-3 py-2 text-left font-medium text-gray-700 border-b border-gray-200">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {sqlResult.results.rows.slice(0, 10).map((row, rowIdx) => (
                        <tr key={rowIdx} className={rowIdx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                          {row.map((cell, cellIdx) => (
                            <td key={cellIdx} className="px-3 py-2 text-gray-900 border-b border-gray-100">
                              {formatCellValue(cell)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  
                  {sqlResult.results.rows.length > 10 && (
                    <div className="p-3 bg-gray-50 text-center text-xs text-gray-600 border-t border-gray-200">
                      Showing first 10 of {sqlResult.results.row_count} rows
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Empty State */}
      {!loading && !sqlResult && (
        <div className="text-center py-12 text-gray-500">
          <div className="text-5xl mb-3">🔍</div>
          <p className="text-lg font-medium text-gray-700 mb-2">
            SQL Explorer
          </p>
          <p className="text-sm text-gray-500">
            Ask questions in natural language and get SQL queries
          </p>
        </div>
      )}
    </div>
  )
}
