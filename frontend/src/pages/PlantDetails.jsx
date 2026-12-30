import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  ExternalLink,
  FlaskConical,
  Leaf,
  MapPin,
  ScanSearch,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import BotanicalVisual from '../components/common/BotanicalVisual'
import Button from '../components/common/Button'
import ErrorState from '../components/common/ErrorState'
import Loader from '../components/common/Loader'
import SafetyNotice from '../components/common/SafetyNotice'
import { getApiErrorMessage, getPlantByClass } from '../services/api'
import { usePageTitle } from '../hooks/usePageTitle'
import {
  formatBotanicalField,
  formatClassLabel,
  getPlantDisplayTitle,
  isFieldAvailable,
} from '../utils/plantFormatting'

const DETAIL_FIELDS = [
  { key: 'description', label: 'Botanical Description', icon: BookOpen },
  { key: 'traditional_uses', label: 'Traditional Uses', icon: Sparkles },
  { key: 'medicinal_uses', label: 'Medicinal Information', icon: FlaskConical },
  { key: 'plant_parts_used', label: 'Plant Parts Used', icon: Leaf },
  { key: 'habitat', label: 'Habitat & Region', icon: MapPin },
  { key: 'precautions', label: 'Precautions', icon: AlertCircle },
  { key: 'toxicity', label: 'Toxicity Information', icon: ShieldAlert },
]

export default function PlantDetails() {
  const { className } = useParams()
  const decodedClass = decodeURIComponent(className || '')

  const [plant, setPlant] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const displayTitle = plant
    ? getPlantDisplayTitle(plant)
    : formatClassLabel(decodedClass)

  usePageTitle(
    displayTitle,
    `Botanical profile, traditional uses, precautions, and classification record for ${displayTitle}.`
  )

  const fetchPlant = useCallback(
    async (signal) => {
      setLoading(true)
      setError(null)
      try {
        const data = await getPlantByClass(decodedClass, { signal })
        setPlant(data)
      } catch (err) {
        if (err?.code === 'ERR_CANCELED') return
        setError(getApiErrorMessage(err, 'Failed to load plant details.'))
      } finally {
        setLoading(false)
      }
    },
    [decodedClass]
  )

  useEffect(() => {
    const controller = new AbortController()
    fetchPlant(controller.signal)
    return () => controller.abort()
  }, [fetchPlant])

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/plants"
          className="inline-flex items-center gap-2 text-sm font-medium text-[#166534] transition-colors hover:text-[#052E16] dark:text-[#4ade80] dark:hover:text-[#86efac]"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Plant Encyclopedia
        </Link>

        <Button to="/identify" size="sm" variant="secondary">
          <ScanSearch className="h-4 w-4" />
          Identify a Leaf
        </Button>
      </div>

      {loading ? (
        <Loader label={`Loading botanical profile for ${decodedClass}...`} />
      ) : error ? (
        <ErrorState
          title="Plant record unavailable"
          message={error}
          onRetry={() => fetchPlant()}
          secondaryAction={
            <Button to="/plants" variant="primary" size="sm">
              Browse Encyclopedia
            </Button>
          }
        />
      ) : (
        <div className="space-y-6">
          <div className="overflow-hidden rounded-3xl border border-[#e2e8de] bg-white shadow-xs dark:border-[#1c3a29] dark:bg-[#0c1f15]">
            <div className="grid md:grid-cols-12">
              <div className="md:col-span-5">
                <BotanicalVisual
                  imageUrl={plant.image_url}
                  className={plant.class_name}
                  family={plant.family}
                  alt={displayTitle}
                  aspectClass="h-64 md:h-full min-h-[260px]"
                />
              </div>

              <div className="p-6 sm:p-8 md:col-span-7">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-[#dcfce7] px-3 py-1 font-mono text-xs font-semibold text-[#052E16] dark:bg-[#11291c] dark:text-[#86efac]">
                    Class: {plant.class_name}
                  </span>
                  {isFieldAvailable(plant.family) && (
                    <span className="rounded-full border border-[#e2e8de] px-3 py-1 text-xs font-medium text-[#166534] dark:border-[#1c3a29] dark:text-[#4ade80]">
                      Family: {plant.family}
                    </span>
                  )}
                </div>

                <h1 className="mt-4 font-editorial text-3xl font-bold text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
                  {displayTitle}
                </h1>

                <dl className="mt-5 grid gap-3 rounded-2xl border border-[#e2e8de] bg-[#f8faf5] p-4 text-sm sm:grid-cols-2 dark:border-[#1c3a29] dark:bg-[#07140d]">
                  <div>
                    <dt className="text-xs font-medium text-[#64748B] dark:text-[#94a99c]">
                      Common Name
                    </dt>
                    <dd className="mt-0.5 font-medium text-[#172B20] dark:text-[#eef6f0]">
                      {formatBotanicalField(plant.common_name)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs font-medium text-[#64748B] dark:text-[#94a99c]">
                      Scientific Name
                    </dt>
                    <dd
                      className={`mt-0.5 font-medium text-[#172B20] dark:text-[#eef6f0] ${
                        isFieldAvailable(plant.scientific_name) ? 'italic' : ''
                      }`}
                    >
                      {formatBotanicalField(plant.scientific_name)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs font-medium text-[#64748B] dark:text-[#94a99c]">
                      Botanical Family
                    </dt>
                    <dd className="mt-0.5 font-medium text-[#172B20] dark:text-[#eef6f0]">
                      {formatBotanicalField(plant.family)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs font-medium text-[#64748B] dark:text-[#94a99c]">
                      Database Record ID
                    </dt>
                    <dd className="mt-0.5 font-mono text-xs text-[#172B20] dark:text-[#eef6f0]">
                      #{plant.id}
                    </dd>
                  </div>
                </dl>

                {isFieldAvailable(plant.reference_url) && (
                  <div className="mt-5">
                    <a
                      href={plant.reference_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#d4dfd0] px-4 py-2 text-xs font-semibold text-[#166534] transition-colors hover:bg-[#dcfce7]/60 dark:border-[#1c3a29] dark:text-[#4ade80] dark:hover:bg-[#11291c]"
                    >
                      Consult External Reference
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                )}
              </div>
            </div>
          </div>

          <SafetyNotice />

          <div className="grid gap-4 sm:grid-cols-2">
            {DETAIL_FIELDS.map(({ key, label, icon: Icon }) => {
              const available = isFieldAvailable(plant[key])
              return (
                <section
                  key={key}
                  className="rounded-2xl border border-[#e2e8de] bg-white p-5 dark:border-[#1c3a29] dark:bg-[#0c1f15]"
                >
                  <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-[#166534] uppercase dark:text-[#4ade80]">
                    <Icon className="h-4 w-4" />
                    {label}
                  </div>
                  <p
                    className={`mt-2.5 text-sm leading-relaxed ${
                      available
                        ? 'text-[#172B20] dark:text-[#eef6f0]'
                        : 'italic text-[#64748B] dark:text-[#94a99c]'
                    }`}
                  >
                    {formatBotanicalField(plant[key])}
                  </p>
                </section>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
