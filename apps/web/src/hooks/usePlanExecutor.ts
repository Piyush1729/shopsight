import { useState, useEffect, useCallback } from 'react'
import { getPlanStatus } from '../api/client'
import type { Plan } from '../types'

interface UsePlanExecutorReturn {
  plan: Plan | null
  isPolling: boolean
  startPolling: (traceId: string) => void
  stopPolling: () => void
}

export function usePlanExecutor(): UsePlanExecutorReturn {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [isPolling, setIsPolling] = useState(false)
  const [pollingInterval, setPollingInterval] = useState<NodeJS.Timeout | null>(null)

  const startPolling = useCallback((traceId: string) => {
    if (pollingInterval) {
      clearInterval(pollingInterval)
    }

    setIsPolling(true)
    
    const interval = setInterval(async () => {
      try {
        const updatedPlan = await getPlanStatus(traceId)
        setPlan(updatedPlan)
        
        // Stop polling if all steps are completed or failed
        const allStepsDone = updatedPlan.steps.every(
          step => step.status === 'completed' || step.status === 'failed'
        )
        
        if (allStepsDone) {
          clearInterval(interval)
          setIsPolling(false)
          setPollingInterval(null)
        }
      } catch (error) {
        console.error('Failed to poll plan status:', error)
        // Stop polling on error
        clearInterval(interval)
        setIsPolling(false)
        setPollingInterval(null)
      }
    }, 1000) // Poll every second
    
    setPollingInterval(interval)
  }, [pollingInterval])

  const stopPolling = useCallback(() => {
    if (pollingInterval) {
      clearInterval(pollingInterval)
      setPollingInterval(null)
    }
    setIsPolling(false)
  }, [pollingInterval])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pollingInterval) {
        clearInterval(pollingInterval)
      }
    }
  }, [pollingInterval])

  return {
    plan,
    isPolling,
    startPolling,
    stopPolling
  }
}
