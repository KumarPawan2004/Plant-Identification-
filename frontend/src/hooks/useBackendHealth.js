import { useCallback, useEffect, useState } from 'react'
import { checkHealth } from '../services/api'

export function useBackendHealth() {
  const [health, setHealth] = useState({
    status: 'checking',
    database: null,
    model: null,
  })

  const refreshHealth = useCallback(async (signal) => {
    try {
      const data = await checkHealth({ signal })
      setHealth({
        status:
          data?.status === 'healthy'
            ? 'healthy'
            : data?.status === 'degraded'
              ? 'degraded'
              : 'unhealthy',
        database: data?.database || null,
        model: data?.model || null,
      })
    } catch (error) {
      if (error?.code === 'ERR_CANCELED') return
      setHealth({
        status: 'unhealthy',
        database: 'unreachable',
        model: 'unknown',
      })
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => {
      refreshHealth(controller.signal)
    }, 0)

    const interval = setInterval(() => {
      refreshHealth()
    }, 60000)

    return () => {
      clearTimeout(timer)
      clearInterval(interval)
      controller.abort()
    }
  }, [refreshHealth])

  return { ...health, refreshHealth }
}
