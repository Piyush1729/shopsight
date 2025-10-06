import { useRef } from 'react'
import type { SearchResult } from '../types'

interface SearchBoxProps {
  value: string
  onChange: (value: string) => void
  loading?: boolean
  results?: SearchResult | null
  onItemClick?: (itemId: string) => void
  error?: string | null
}

export default function SearchBox({ 
  value, 
  onChange, 
  loading, 
  results, 
  onItemClick,
  error 
}: SearchBoxProps) {
  const dropdownRef = useRef<HTMLDivElement>(null)
  const showDropdown = value.length >= 2 && (loading || results || error)

  return (
    <div className="relative">
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Search products by name, SKU, or category..."
        className="w-full px-4 py-3 pl-12 text-lg text-gray-900 bg-white border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none placeholder:text-gray-400"
      />
      <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">
        {loading ? (
          <svg className="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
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
        ) : (
          <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
        )}
      </div>

      {/* Dropdown Results */}
      {showDropdown && (
        <div 
          ref={dropdownRef}
          className="absolute top-full mt-2 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-96 overflow-y-auto z-50"
        >
          {loading && !results && (
            <div className="p-4 space-y-3">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="animate-pulse">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
                  <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                </div>
              ))}
            </div>
          )}

          {error && (
            <div className="p-4 text-red-600 text-sm">
              {error}
            </div>
          )}

          {results && results.count === 0 && (
            <div className="p-4 text-gray-500 text-center">
              <div className="text-3xl mb-2">🔍</div>
              <p>No products found for "{results.query}"</p>
              <p className="text-xs mt-1">Try different keywords</p>
            </div>
          )}

          {results && results.count > 0 && (
            <div className="py-2">
              <div className="px-4 py-2 text-xs text-gray-500 border-b border-gray-100">
                {results.count} result{results.count !== 1 ? 's' : ''} found
              </div>
              {results.results.map((item) => (
                <button
                  key={item.item_id}
                  onClick={() => onItemClick?.(item.item_id)}
                  className="w-full px-4 py-3 hover:bg-gray-50 transition-colors text-left border-b border-gray-100 last:border-b-0"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <h4 className="font-medium text-gray-900 truncate">{item.title}</h4>
                      <div className="mt-1 flex items-center space-x-2 text-xs text-gray-600">
                        <span className="font-mono bg-gray-100 px-1.5 py-0.5 rounded">
                          {item.sku}
                        </span>
                        <span className="text-primary-600">{item.category}</span>
                      </div>
                    </div>
                    <div className="ml-4 text-right flex-shrink-0">
                      <div className="text-lg font-semibold text-gray-900">
                        ${item.price.toFixed(2)}
                      </div>
                      <div className="text-xs text-gray-400">View →</div>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
