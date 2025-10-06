import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import SearchBox from '../components/SearchBox'
import { searchProducts } from '../api/client'
import type { SearchResult } from '../types'

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    if (query.length < 2) {
      setResults(null)
      setError(null)
      return
    }

    const timer = setTimeout(async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await searchProducts(query)
        setResults(data)
      } catch (err) {
        setError('Failed to search products. Is the API running?')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }, 300) // Debounce 300ms

    return () => clearTimeout(timer)
  }, [query])

  const handleItemClick = (itemId: string) => {
    navigate(`/item/${itemId}`)
  }

  return (
    <div className="space-y-8">
      {/* Hero Section */}
      <div className="text-center space-y-4">
        <h2 className="text-4xl font-bold text-gray-900">Find Product Insights</h2>
        <p className="text-lg text-gray-600">
          Search for products, view sales trends, and get AI-powered insights
        </p>
      </div>

      {/* Search Box with Dropdown */}
      <div className="max-w-2xl mx-auto">
        <SearchBox 
          value={query} 
          onChange={setQuery} 
          loading={loading}
          results={results}
          error={error}
          onItemClick={handleItemClick}
        />
      </div>

      {/* Empty State */}
      {!query && (
        <div className="text-center text-gray-500 py-12">
          <div className="text-6xl mb-4">🔎</div>
          <p className="text-xl font-medium text-gray-700 mb-2">
            Start searching for products
          </p>
          <p className="text-sm">
            Try searching for "Pro", "Widget", or "Kit"
          </p>
        </div>
      )}
    </div>
  )
}
