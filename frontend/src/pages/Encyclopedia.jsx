import { useCallback, useEffect, useMemo, useState } from 'react'
import { ArrowDownAZ, ArrowUpZA, Filter, Search, X } from 'lucide-react'
import PlantGrid from '../components/plants/PlantGrid'
import ErrorState from '../components/common/ErrorState'
import EmptyState from '../components/common/EmptyState'
import { getAllPlants, getApiErrorMessage } from '../services/api'
import { usePageTitle } from '../hooks/usePageTitle'
import { getPlantDisplayTitle } from '../utils/plantFormatting'

export default function Encyclopedia() {
  usePageTitle(
    'Plant Encyclopedia',
    'Browse and search all supported medicinal, horticultural, and food crop plant classes.'
  )

  const [plants, setPlants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [searchQuery, setSearchQuery] = useState('')
  const [selectedFamily, setSelectedFamily] = useState('ALL')
  const [sortOrder, setSortOrder] = useState('asc')

  const fetchPlants = useCallback(async (signal, retryCount = 0) => {
    setLoading(true)
    setError(null)
    try {
      const data = await getAllPlants({ signal })
      setPlants(data.plants || [])
      setLoading(false)
    } catch (err) {
      if (signal?.aborted || err?.code === 'ERR_CANCELED') return
      if (!err?.response && retryCount < 2) {
        setTimeout(() => {
          if (!signal?.aborted) {
            fetchPlants(signal, retryCount + 1)
          }
        }, 2000)
        return
      }
      setError(getApiErrorMessage(err, 'Failed to load plant encyclopedia.'))
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    fetchPlants(controller.signal)
    return () => controller.abort()
  }, [fetchPlants])

  const families = useMemo(() => {
    const set = new Set()
    plants.forEach((plant) => {
      if (plant.family && plant.family.trim()) {
        set.add(plant.family.trim())
      }
    })
    return Array.from(set).sort((a, b) => a.localeCompare(b))
  }, [plants])

  const filteredPlants = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()

    const list = plants.filter((plant) => {
      if (selectedFamily !== 'ALL') {
        if ((plant.family || '').trim() !== selectedFamily) return false
      }

      if (!q) return true

      const classMatch = (plant.class_name || '').toLowerCase().includes(q)
      const commonMatch = (plant.common_name || '').toLowerCase().includes(q)
      const scientificMatch = (plant.scientific_name || '').toLowerCase().includes(q)
      const displayMatch = getPlantDisplayTitle(plant).toLowerCase().includes(q)

      return classMatch || commonMatch || scientificMatch || displayMatch
    })

    return list.sort((a, b) => {
      const nameA = getPlantDisplayTitle(a)
      const nameB = getPlantDisplayTitle(b)
      return sortOrder === 'asc'
        ? nameA.localeCompare(nameB)
        : nameB.localeCompare(nameA)
    })
  }, [plants, searchQuery, selectedFamily, sortOrder])

  const clearFilters = () => {
    setSearchQuery('')
    setSelectedFamily('ALL')
    setSortOrder('asc')
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 border-b border-[#e2e8de] pb-8 md:flex-row md:items-end dark:border-[#1c3a29]">
        <div>
          <h1 className="font-editorial text-3xl font-bold tracking-tight text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
            Plant Encyclopedia
          </h1>
          <p className="mt-2 max-w-2xl text-base text-[#64748B] dark:text-[#94a99c]">
            Explore all supported plant classes (medicinal, horticultural, and food crops)
            stored in Supabase PostgreSQL. Search by class name, common name, or scientific name.
          </p>
        </div>

        <div className="inline-flex items-center gap-2 self-start rounded-xl border border-[#e2e8de] bg-white px-4 py-2.5 text-sm font-medium text-[#172B20] md:self-auto dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:text-[#eef6f0]">
          <span className="text-xs text-[#64748B] dark:text-[#94a99c]">Showing</span>
          <span className="font-bold text-[#166534] dark:text-[#4ade80]">
            {loading ? '—' : filteredPlants.length}
          </span>
          <span className="text-xs text-[#64748B] dark:text-[#94a99c]">
            of {loading ? '—' : plants.length} classes
          </span>
        </div>
      </div>

      <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-[#e2e8de] bg-white p-4 sm:flex-row sm:items-center dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
          <label htmlFor="plant-search" className="sr-only">
            Search plants by class name, common name, or scientific name
          </label>
          <input
            id="plant-search"
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by class, common, or scientific name (e.g., Tulasi, Holy Basil)..."
            className="w-full rounded-xl border border-[#e2e8de] bg-[#f8faf5] py-2.5 pr-9 pl-10 text-sm text-[#172B20] placeholder-[#64748B] focus:border-[#16A34A] focus:outline-none dark:border-[#1c3a29] dark:bg-[#07140d] dark:text-[#eef6f0] dark:placeholder-[#94a99c]"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              aria-label="Clear search query"
              className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded-md p-1 text-[#64748B] hover:bg-black/5 dark:hover:bg-white/10 cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {families.length > 0 && (
            <div className="relative flex items-center">
              <Filter className="pointer-events-none absolute left-3 h-4 w-4 text-[#64748B]" />
              <label htmlFor="family-filter" className="sr-only">
                Filter by plant family
              </label>
              <select
                id="family-filter"
                value={selectedFamily}
                onChange={(e) => setSelectedFamily(e.target.value)}
                className="rounded-xl border border-[#e2e8de] bg-[#f8faf5] py-2.5 pr-8 pl-9 text-sm text-[#172B20] focus:border-[#16A34A] focus:outline-none dark:border-[#1c3a29] dark:bg-[#07140d] dark:text-[#eef6f0]"
              >
                <option value="ALL">All Families ({families.length})</option>
                {families.map((family) => (
                  <option key={family} value={family}>
                    {family}
                  </option>
                ))}
              </select>
            </div>
          )}

          <button
            type="button"
            onClick={() => setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'))}
            aria-label={`Sort alphabetically (${sortOrder === 'asc' ? 'A to Z' : 'Z to A'})`}
            className="inline-flex items-center gap-2 rounded-xl border border-[#e2e8de] bg-[#f8faf5] px-3.5 py-2.5 text-sm font-medium text-[#172B20] transition-colors hover:bg-[#f1f5ed] dark:border-[#1c3a29] dark:bg-[#07140d] dark:text-[#eef6f0] dark:hover:bg-[#11291c] cursor-pointer"
          >
            {sortOrder === 'asc' ? (
              <>
                <ArrowDownAZ className="h-4 w-4 text-[#166534] dark:text-[#4ade80]" />
                A–Z
              </>
            ) : (
              <>
                <ArrowUpZA className="h-4 w-4 text-[#166534] dark:text-[#4ade80]" />
                Z–A
              </>
            )}
          </button>
        </div>
      </div>

      <div className="mt-8">
        {error ? (
          <ErrorState
            title="Could not load plant encyclopedia"
            message={error}
            onRetry={() => fetchPlants()}
          />
        ) : !loading && filteredPlants.length === 0 ? (
          <EmptyState
            title="No plants match your search"
            description="No botanical records matched your current search or family filter."
            actionLabel="Reset Filters"
            onAction={clearFilters}
          />
        ) : (
          <PlantGrid plants={filteredPlants} loading={loading} />
        )}
      </div>
    </div>
  )
}
