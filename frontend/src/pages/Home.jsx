import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Cpu,
  ScanSearch,
  UploadCloud,
} from 'lucide-react'
import Button from '../components/common/Button'
import PlantGrid from '../components/plants/PlantGrid'
import ErrorState from '../components/common/ErrorState'
import { getAllPlants, getApiErrorMessage } from '../services/api'
import { usePageTitle } from '../hooks/usePageTitle'

const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Upload a Plant Photograph',
    description:
      'Drag and drop or capture a clear JPEG/PNG leaf photograph (up to 10 MB) from desktop or mobile.',
    icon: UploadCloud,
  },
  {
    step: '02',
    title: 'AI Analyzes the Image',
    description:
      'FastAPI validates and pad-resizes the image to 128×128 RGB before running the Optimized Keras CNN.',
    icon: Cpu,
  },
  {
    step: '03',
    title: 'Receive Top-3 Predictions',
    description:
      'Inspect the primary predicted species, animated confidence heuristic bar, and top three candidate scores.',
    icon: BarChart3,
  },
  {
    step: '04',
    title: 'Explore Botanical Records',
    description:
      'Read structured scientific taxonomy, traditional uses, precautions, and toxicity notes from Supabase.',
    icon: BookOpen,
  },
]

const TECH_STACK = [
  { name: 'React', role: 'Component UI & Routing' },
  { name: 'FastAPI', role: 'Async REST & Inference API' },
  { name: 'TensorFlow', role: 'Tensor Preprocessing' },
  { name: 'Keras', role: 'Optimized Sequential CNN' },
  { name: 'Supabase', role: 'Managed Cloud Postgres' },
  { name: 'PostgreSQL', role: 'Relational Botanical Store' },
]

export default function Home() {
  usePageTitle(
    null,
    'PlantID — Discover Nature Through Artificial Intelligence. Identify medicinal, horticultural, and food crop plants with deep learning and Supabase records.'
  )

  const [plants, setPlants] = useState([])
  const [loadingPlants, setLoadingPlants] = useState(true)
  const [plantsError, setPlantsError] = useState(null)

  const loadFeatured = async (signal, retryCount = 0) => {
    setLoadingPlants(true)
    setPlantsError(null)
    try {
      const data = await getAllPlants({ signal })
      setPlants(data.plants || [])
      setLoadingPlants(false)
    } catch (err) {
      if (signal?.aborted || err?.code === 'ERR_CANCELED') return
      if (!err?.response && retryCount < 2) {
        setTimeout(() => {
          if (!signal?.aborted) {
            loadFeatured(signal, retryCount + 1)
          }
        }, 2000)
        return
      }
      setPlantsError(getApiErrorMessage(err, 'Could not load featured plants.'))
      setLoadingPlants(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadFeatured(controller.signal)
    return () => controller.abort()
  }, [])

  const featuredPlants = useMemo(() => {
    if (!plants.length) return []
    const priorityOrder = ['Tulasi', 'Aloevera', 'Ashwagandha', 'Neem']
    const prioritized = [...plants].sort((a, b) => {
      const aRich = (a.common_name ? 2 : 0) + (a.description ? 1 : 0)
      const bRich = (b.common_name ? 2 : 0) + (b.description ? 1 : 0)
      if (aRich !== bRich) return bRich - aRich
      const aIdx = priorityOrder.indexOf(a.class_name)
      const bIdx = priorityOrder.indexOf(b.class_name)
      if (aIdx !== -1 && bIdx !== -1) return aIdx - bIdx
      if (aIdx !== -1) return -1
      if (bIdx !== -1) return 1
      return a.class_name.localeCompare(b.class_name)
    })
    return prioritized.slice(0, 4)
  }, [plants])

  return (
    <div>
      {/* Hero Section */}
      <section className="botanical-grid-bg border-b border-[#e2e8de]">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="max-w-3xl"
          >
            <h1 className="font-editorial text-4xl font-bold tracking-tight text-[#052E16] sm:text-5xl lg:text-[3.35rem] lg:leading-[1.12]">
              Discover Nature Through{' '}
              <span className="text-[#166534]">
                Artificial Intelligence
              </span>
            </h1>

            <p className="mt-5 max-w-2xl text-base leading-relaxed text-[#64748B] sm:text-lg">
              PlantID pairs a custom Enhanced CNN (Model 4 V4) with a Supabase PostgreSQL
              botanical encyclopedia to classify{' '}
              {plants.length || 90} plant classes — spanning medicinal, horticultural, and
              food crop species — in seconds.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Button to="/identify" size="lg" variant="primary">
                <ScanSearch className="h-5 w-5" />
                Identify a Plant
              </Button>
              <Button to="/plants" size="lg" variant="secondary">
                Explore Plants
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-[#64748B]">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                Closed-set {plants.length || 90}-class classifier
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                93.61% top-3 accuracy
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                Live FastAPI + PostgreSQL
              </span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Statistics Section */}
      <section className="border-b border-[#e2e8de] bg-white dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-6 px-4 py-10 sm:px-6 lg:grid-cols-4 lg:px-8">
          <div className="rounded-2xl bg-[#f8faf5] p-5 dark:bg-[#07140d]">
            <p className="text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
              94.84%
            </p>
            <p className="mt-1 text-sm font-medium text-[#166534] dark:text-[#4ade80]">
              High-Conf. Test Acc
            </p>
            <p className="mt-0.5 text-xs text-[#64748B] dark:text-[#94a99c]">
              58.22% coverage (≥ 85% conf.)
            </p>
          </div>

          <div className="rounded-2xl bg-[#f8faf5] p-5 dark:bg-[#07140d]">
            <p className="text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
              {plants.length || 90}
            </p>
            <p className="mt-1 text-sm font-medium text-[#166534] dark:text-[#4ade80]">
              Plant Classes
            </p>
            <p className="mt-0.5 text-xs text-[#64748B] dark:text-[#94a99c]">
              Medicinal, horticultural & crops
            </p>
          </div>

          <div className="rounded-2xl bg-[#f8faf5] p-5 dark:bg-[#07140d]">
            <p className="text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
              93.61%
            </p>
            <p className="mt-1 text-sm font-medium text-[#166534] dark:text-[#4ade80]">
              Top-3 Test Accuracy
            </p>
            <p className="mt-0.5 text-xs text-[#64748B] dark:text-[#94a99c]">
              Model 4 V4 (78.04% top-1)
            </p>
          </div>

          <div className="rounded-2xl bg-[#f8faf5] p-5 dark:bg-[#07140d]">
            <p className="text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
              160×160
            </p>
            <p className="mt-1 text-sm font-medium text-[#166534] dark:text-[#4ade80]">
              RGB Input Tensor
            </p>
            <p className="mt-0.5 text-xs text-[#64748B] dark:text-[#94a99c]">
              Aspect-ratio pad-resized
            </p>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <span className="text-xs font-semibold tracking-wider text-[#166534] uppercase dark:text-[#4ade80]">
            Workflow
          </span>
          <h2 className="mt-2 font-editorial text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
            How PlantID Works
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            From raw leaf photography to structured botanical information in four
            transparent steps.
          </p>
        </div>

        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {HOW_IT_WORKS.map((item) => {
            const Icon = item.icon
            return (
              <div
                key={item.step}
                className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]"
              >
                <div className="flex items-center justify-between">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="font-mono text-xs font-bold text-[#64748B] dark:text-[#94a99c]">
                    {item.step}
                  </span>
                </div>
                <h3 className="mt-4 font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
                  {item.description}
                </p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Featured Plants from Supabase */}
      <section className="border-y border-[#e2e8de] bg-white/70 py-16 dark:border-[#1c3a29] dark:bg-[#0c1f15]/50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <span className="text-xs font-semibold tracking-wider text-[#166534] uppercase dark:text-[#4ade80]">
                Live Database Records
              </span>
              <h2 className="mt-2 font-editorial text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
                Featured Plants
              </h2>
              <p className="mt-2 max-w-2xl text-sm text-[#64748B] dark:text-[#94a99c]">
                Fetched directly from Supabase PostgreSQL. Click any species to view
                its full botanical profile.
              </p>
            </div>

            <Button to="/plants" variant="secondary" size="sm">
              View All {plants.length || 90} Plants
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>

          <div className="mt-8">
            {plantsError ? (
              <ErrorState
                title="Featured plants unavailable"
                message={plantsError}
                onRetry={() => loadFeatured()}
              />
            ) : (
              <PlantGrid
                plants={featuredPlants}
                loading={loadingPlants}
                skeletonCount={4}
              />
            )}
          </div>
        </div>
      </section>

      {/* Technology Stack */}
      <section className="border-t border-[#e2e8de] bg-white py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <span className="text-xs font-semibold tracking-wider text-[#166534] uppercase">
              Production Stack
            </span>
            <h2 className="mt-2 font-editorial text-2xl font-bold text-[#052E16]">
              Built on Proven Full-Stack & ML Technologies
            </h2>
          </div>

          <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {TECH_STACK.map((tech) => (
              <div
                key={tech.name}
                className="rounded-2xl border border-[#e2e8de] bg-[#f8faf5] p-4 text-center"
              >
                <p className="font-sans text-sm font-bold text-[#052E16]">
                  {tech.name}
                </p>
                <p className="mt-1 text-xs text-[#64748B]">
                  {tech.role}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}
