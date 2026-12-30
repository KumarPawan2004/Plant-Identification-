import { useCallback, useState } from 'react'

const HISTORY_KEY = 'plantid-prediction-history'
const MAX_ITEMS = 12

function readStoredHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function usePredictionHistory() {
  const [history, setHistory] = useState(readStoredHistory)

  const persist = (next) => {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(next))
    } catch {
      // Ignore storage errors
    }
  }

  // Only non-sensitive metadata is persisted; uploaded images are never stored.
  const addHistoryEntry = useCallback((result) => {
    if (!result?.predicted_plant) return

    const entry = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      timestamp: new Date().toISOString(),
      predicted_plant: result.predicted_plant,
      is_supported_plant: result.is_supported_plant !== false,
      common_name: result.plant_information?.common_name || null,
      scientific_name: result.plant_information?.scientific_name || null,
      family: result.plant_information?.family || null,
      confidence: result.confidence,
      top_predictions: result.top_predictions || [],
    }

    setHistory((prev) => {
      const next = [entry, ...prev].slice(0, MAX_ITEMS)
      persist(next)
      return next
    })
  }, [])

  const removeHistoryEntry = useCallback((id) => {
    setHistory((prev) => {
      const next = prev.filter((item) => item.id !== id)
      persist(next)
      return next
    })
  }, [])

  const clearHistory = useCallback(() => {
    setHistory([])
    try {
      localStorage.removeItem(HISTORY_KEY)
    } catch {
      // Ignore storage errors
    }
  }, [])

  return { history, addHistoryEntry, removeHistoryEntry, clearHistory }
}
