import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import SalesChart from '../components/SalesChart'
import InsightCard from '../components/InsightCard'
import SqlExplorer from '../components/SqlExplorer'
import PlanTracePanel from '../components/PlanTracePanel'
import { getSalesHistory, generateInsight, generatePlan, executePlan } from '../api/client'
import { usePlanExecutor } from '../hooks/usePlanExecutor'
import { plan_for_question } from '../utils/planning'
import type { SalesHistory, Insight, Plan } from '../types'

export default function ItemPage() {
  const { itemId } = useParams<{ itemId: string }>()
  const navigate = useNavigate()
  const [salesData, setSalesData] = useState<SalesHistory | null>(null)
  const [insight, setInsight] = useState<Insight | null>(null)
  const [loading, setLoading] = useState(true)
  const [insightLoading, setInsightLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'insight' | 'sql'>('insight')
  
  // Use plan executor hook for real-time updates
  const { plan, isPolling, startPolling, stopPolling } = usePlanExecutor()

  useEffect(() => {
    if (!itemId) return

    const fetchSalesData = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await getSalesHistory(itemId, 730)
        setSalesData(data)
      } catch (err) {
        setError('Failed to load sales data')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }

    fetchSalesData()
  }, [itemId])

  const handleGenerateInsight = async (question?: string) => {
    if (!itemId) return

    const questionText = question || "Why did sales dip in the last quarter?"
    
    setInsightLoading(true)
    setError(null)
    try {
      // Generate plan first
      const generatedPlan = await generatePlan(questionText, itemId)
      
      // Start polling for plan updates
      startPolling(generatedPlan.trace_id)
      
      // Execute the plan
      const data = await executePlan(questionText, itemId)
      setInsight(data)
    } catch (err) {
      console.error('Failed to generate insight:', err)
      setError('Failed to generate insight. Please check if the API server is running.')
      stopPolling()
    } finally {
      setInsightLoading(false)
    }
  }

  const handleDemoAnalysis = async () => {
    const question = "Why did sales dip in the last quarter?"
    await handleGenerateInsight(question)
  }

  const handleDemoForecast = async () => {
    const question = "Forecast next week's sales performance"
    await handleGenerateInsight(question)
  }

  if (loading) {
    return (
      <div className="space-y-6 animate-in fade-in duration-300">
        {/* Header Skeleton */}
        <div>
          <div className="h-4 w-24 bg-gray-200 rounded mb-2 animate-pulse"></div>
          <div className="h-8 w-48 bg-gray-300 rounded mb-2 animate-pulse"></div>
          <div className="h-4 w-64 bg-gray-200 rounded animate-pulse"></div>
        </div>

        {/* Content Skeleton */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column */}
          <div className="lg:col-span-2 space-y-6">
            {/* Chart Skeleton */}
            <div className="bg-white border border-gray-200 rounded-lg p-6">
              <div className="h-6 w-32 bg-gray-300 rounded mb-2 animate-pulse"></div>
              <div className="h-4 w-48 bg-gray-200 rounded mb-6 animate-pulse"></div>
              <div className="space-y-4">
                <div className="h-48 bg-gray-100 rounded animate-pulse"></div>
                <div className="h-48 bg-gray-100 rounded animate-pulse"></div>
              </div>
            </div>
            
            {/* Insight Skeleton */}
            <div className="bg-white border border-gray-200 rounded-lg p-6">
              <div className="h-6 w-40 bg-gray-300 rounded mb-4 animate-pulse"></div>
              <div className="space-y-2">
                <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
                <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
                <div className="h-4 w-3/4 bg-gray-200 rounded animate-pulse"></div>
              </div>
            </div>
          </div>

          {/* Right Column Skeleton */}
          <div className="lg:col-span-1">
            <div className="bg-white border border-gray-200 rounded-lg p-6 h-64 animate-pulse"></div>
          </div>
        </div>
      </div>
    )
  }

  if (error || !salesData) {
    return (
      <div className="max-w-2xl mx-auto text-center py-12">
        <div className="bg-red-50 border border-red-200 rounded-lg p-8">
          <div className="text-5xl mb-4">⚠️</div>
          <h3 className="text-xl font-semibold text-red-900 mb-2">
            {error ? 'Failed to Load Data' : 'Item Not Found'}
          </h3>
          <p className="text-red-700 mb-6">
            {error || 'The requested item could not be found'}
          </p>
          <button
            onClick={() => navigate('/')}
            className="inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            ← Back to search
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <button
            onClick={() => navigate('/')}
            className="text-primary-600 hover:text-primary-700 font-medium mb-2 inline-flex items-center"
          >
            ← Back to search
          </button>
          <h2 className="text-3xl font-bold text-gray-900">{salesData.title}</h2>
          <div className="text-gray-600 mt-1 space-y-1">
            <p className="text-sm">
              <span className="font-medium">Category:</span> {salesData.category} | 
              <span className="font-medium ml-2">SKU:</span> {salesData.sku} | 
              <span className="font-medium ml-2">Price:</span> ${salesData.price.toFixed(2)}
            </p>
            <p>
              {salesData.total_units.toLocaleString()} units sold | $
              {salesData.total_revenue.toLocaleString()} revenue (
              {salesData.window_days} days)
            </p>
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Chart and Tabbed Content */}
        <div className="lg:col-span-2 space-y-6">
          <SalesChart data={salesData} />
          
          {/* Tab Navigation */}
          <div className="bg-white border border-gray-200 rounded-lg">
            <div className="border-b border-gray-200">
              <nav className="flex space-x-8 px-6" aria-label="Tabs">
                <button
                  onClick={() => setActiveTab('insight')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                    activeTab === 'insight'
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  🤖 AI Insight
                </button>
                <button
                  onClick={() => setActiveTab('sql')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                    activeTab === 'sql'
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  🔍 SQL Explorer
                </button>
              </nav>
            </div>
            
            {/* Tab Content */}
            <div className="p-0">
              {activeTab === 'insight' && (
                <div className="p-6 pt-0">
                  <InsightCard
                    insight={insight}
                    loading={insightLoading}
                    onGenerate={handleGenerateInsight}
                    error={error}
                  />
                </div>
              )}
              
              {activeTab === 'sql' && (
                <div className="p-6 pt-0">
                  <SqlExplorer onError={setError} />
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column - Plan & Trace Panel */}
        <div className="lg:col-span-1 space-y-4">
          {/* Demo Buttons */}
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <h4 className="text-sm font-medium text-gray-700 mb-3">Demo Plan Flows</h4>
            <div className="space-y-2">
              <button
                onClick={handleDemoAnalysis}
                className="w-full text-left px-3 py-2 text-sm bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded text-blue-700 transition-colors"
              >
                📊 Analysis Flow: "Why did sales dip..."
              </button>
              <button
                onClick={handleDemoForecast}
                className="w-full text-left px-3 py-2 text-sm bg-purple-50 hover:bg-purple-100 border border-purple-200 rounded text-purple-700 transition-colors"
              >
                🔮 Forecast Flow: "Forecast next week..."
              </button>
            </div>
          </div>
          
          <PlanTracePanel plan={plan} insight={insight} />
        </div>
      </div>
    </div>
  )
}
