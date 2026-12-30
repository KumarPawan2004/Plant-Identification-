import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  AlertCircle,
  BookOpen,
  Check,
  Copy,
  Download,
  ExternalLink,
  FlaskConical,
  Leaf,
  MapPin,
  RotateCcw,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import { useState } from 'react'
import Button from '../common/Button'
import SafetyNotice from '../common/SafetyNotice'
import ConfidenceBar from './ConfidenceBar'
import TopPredictions from './TopPredictions'
import {
  formatBotanicalField,
  formatClassLabel,
  getPlantDisplayTitle,
  isFieldAvailable,
} from '../../utils/plantFormatting'
import { buildPredictionSummaryText, downloadPredictionReport } from '../../utils/reportExport'
import { useToast } from '../../context/ToastContext'

const BOTANICAL_SECTIONS = [
  { key: 'description', label: 'Botanical Description', icon: BookOpen },
  { key: 'traditional_uses', label: 'Traditional Uses', icon: Sparkles },
  { key: 'medicinal_uses', label: 'Medicinal Information', icon: FlaskConical },
  { key: 'plant_parts_used', label: 'Plant Parts Used', icon: Leaf },
  { key: 'habitat', label: 'Habitat & Distribution', icon: MapPin },
  { key: 'precautions', label: 'Precautions', icon: AlertCircle },
  { key: 'toxicity', label: 'Toxicity Information', icon: ShieldAlert },
]

export default function PredictionResult({ result, previewUrl, onIdentifyAnother }) {
  const [copied, setCopied] = useState(false)
  const { addToast } = useToast()

  if (!result) return null

  const info = result.plant_information || {}
  const isSupported = result.is_supported_plant !== false
  const totalClasses = result.total_classes || 90
  const isLowConfidence = result.confidence_level === 'low'
  const isNonPlant = result.rejection_reason === 'non_plant_or_unrelated'
  const displayName = !isSupported
    ? isNonPlant
      ? 'Non-Plant or Unrelated Image Detected'
      : 'Unsupported or Uncertain Plant Specimen'
    : info.common_name
      ? getPlantDisplayTitle(info)
      : formatClassLabel(result.predicted_plant)

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(buildPredictionSummaryText(result))
      setCopied(true)
      addToast({
        type: 'success',
        title: 'Summary copied',
        message: 'Prediction report copied to clipboard.',
      })
      setTimeout(() => setCopied(false), 2000)
    } catch {
      addToast({
        type: 'error',
        title: 'Copy failed',
        message: 'Clipboard permission was denied by the browser.',
      })
    }
  }

  const handleDownload = () => {
    downloadPredictionReport(result)
    addToast({
      type: 'success',
      title: 'Report downloaded',
      message: `Saved PlantID_${result.predicted_plant}_Report.txt`,
    })
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="space-y-6"
    >
      <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 shadow-xs dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
          {previewUrl && (
            <div className="w-full shrink-0 overflow-hidden rounded-xl border border-[#e2e8de] bg-[#f1f5ed] lg:w-52 dark:border-[#1c3a29] dark:bg-[#07140d]">
              <img
                src={previewUrl}
                alt={`Uploaded specimen classified as ${displayName}`}
                className="h-48 w-full object-cover lg:h-52"
              />
            </div>
          )}

          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              {isSupported ? (
                isLowConfidence ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-100 px-3 py-1 text-xs font-semibold text-rose-900">
                    Low Confidence Prediction
                  </span>
                ) : (
                  <span className="inline-flex items-center rounded-full bg-[#dcfce7] px-3 py-1 text-xs font-semibold text-[#052E16] dark:bg-[#11291c] dark:text-[#86efac]">
                    {result.confidence_level === 'medium' ? 'Medium Confidence Prediction' : 'Primary Prediction'}
                  </span>
                )
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
                  <ShieldAlert className="h-3.5 w-3.5" />
                  Out-of-Distribution Flag
                </span>
              )}
              {isSupported && (
                <span className="rounded-full border border-[#e2e8de] px-2.5 py-0.5 font-mono text-xs text-[#64748B] dark:border-[#1c3a29] dark:text-[#94a99c]">
                  {result.predicted_plant}
                </span>
              )}
              {result.model_version && (
                <span className="rounded-full border border-[#e2e8de] px-2.5 py-0.5 font-mono text-[11px] text-[#64748B]">
                  {result.model_version}
                </span>
              )}
              {isSupported && isFieldAvailable(info.family) && (
                <span className="rounded-full border border-[#e2e8de] px-2.5 py-0.5 text-xs font-medium text-[#166534] dark:border-[#1c3a29] dark:text-[#4ade80]">
                  Family: {info.family}
                </span>
              )}
            </div>

            <h2 className="mt-3 font-editorial text-3xl font-bold text-[#052E16] dark:text-[#eef6f0]">
              {displayName}
            </h2>

            {isSupported ? (
              <div className="mt-1.5 flex flex-wrap gap-x-6 gap-y-1 text-sm text-[#64748B] dark:text-[#94a99c]">
                <p>
                  <span className="font-medium text-[#172B20] dark:text-[#eef6f0]">
                    Scientific Name:{' '}
                  </span>
                  <span className={isFieldAvailable(info.scientific_name) ? 'italic' : ''}>
                    {formatBotanicalField(info.scientific_name)}
                  </span>
                </p>
                <p>
                  <span className="font-medium text-[#172B20] dark:text-[#eef6f0]">
                    Common Name:{' '}
                  </span>
                  {formatBotanicalField(info.common_name)}
                </p>
              </div>
            ) : (
              <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                {isNonPlant
                  ? 'Our botanical gate detected that this upload is unlikely to be a supported plant leaf (for example, a human photo, object, or unrelated scene). Plant details are withheld for safety.'
                  : `This specimen passed the botanical check but fell outside the learned confidence and feature-similarity envelope for the ${totalClasses} supported plant classes.`}
              </p>
            )}

            <div className="mt-5">
              {isSupported ? (
                <ConfidenceBar
                  confidence={result.confidence}
                  confidenceLevel={result.confidence_level}
                  highThreshold={result.high_confidence_threshold ?? 0.85}
                  lowThreshold={result.low_confidence_threshold ?? 0.6}
                />
              ) : (
                <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
                  <div className="flex items-center justify-between text-xs font-semibold text-amber-900">
                    <span>Botanical Verification Failed</span>
                    <span className="font-mono">
                      Nearest class score: {Number(result.confidence).toFixed(2)}%
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-amber-800">
                    Confidence scores are suppressed as active predictions because this
                    upload did not pass botanical / out-of-distribution checks.
                  </p>
                </div>
              )}
              {result.ai_reasoning && (
                <p className="mt-2.5 rounded-lg border border-[#e2e8de] bg-[#f8faf5] px-3 py-2 text-xs leading-relaxed text-[#172B20] dark:border-[#1c3a29] dark:bg-[#07140d] dark:text-[#eef6f0]">
                  <span className="font-semibold text-[#166534] dark:text-[#4ade80]">
                    Visual Analysis:{' '}
                  </span>
                  {result.ai_reasoning}
                </p>
              )}
              {(result.plant_gate_score != null || result.ood_score != null) && (
                <p className="mt-2 font-mono text-[11px] text-[#64748B]">
                  {[
                    result.plant_gate_score != null ? `Plant Gate Score: ${result.plant_gate_score}` : null,
                    result.ood_score != null ? `Species Similarity: ${result.ood_score}` : null,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              )}
            </div>

            <div className="mt-5 flex flex-wrap gap-2.5">
              <Button variant="primary" size="sm" onClick={onIdentifyAnother}>
                <RotateCcw className="h-4 w-4" />
                Identify Another Plant
              </Button>
              <Button variant="secondary" size="sm" onClick={handleDownload}>
                <Download className="h-4 w-4" />
                Download Report
              </Button>
              <Button variant="secondary" size="sm" onClick={handleCopy}>
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                {copied ? 'Copied' : 'Copy Summary'}
              </Button>
              {isSupported && !isLowConfidence && (
                <Button
                  variant="ghost"
                  size="sm"
                  to={`/plants/${encodeURIComponent(result.predicted_plant)}`}
                >
                  Full Plant Profile
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>

      <SafetyNotice message={result.warning} />

      <div className="rounded-xl border border-[#e2e8de] bg-[#f1f5ed]/80 px-4 py-3 text-xs leading-relaxed text-[#64748B] dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:text-[#94a99c]">
        <span className="font-semibold text-[#172B20] dark:text-[#eef6f0]">
          Closed-Set Model Scope ({totalClasses} Classes):{' '}
        </span>
        This CNN classifier recognizes {totalClasses} predefined plant classes (including
        medicinal plants, horticultural species, and food crops). Confidence is a model score,
        not a guarantee of correctness — unsupported species or non-plant photos will still be
        mapped to the closest class.
      </div>

      <TopPredictions predictions={result.top_predictions} />

      {isSupported && !isLowConfidence && (
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#e2e8de] pb-4 dark:border-[#1c3a29]">
          <div>
            <h3 className="font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
              Botanical & Medicinal Dossier
            </h3>
            <p className="text-xs text-[#64748B] dark:text-[#94a99c]">
              {result.plant_information
                ? 'Retrieved live from Supabase PostgreSQL for class '
                : 'Supabase botanical record temporarily unreachable for class '}
              <span className="font-mono">{result.predicted_plant}</span>
            </p>
          </div>
          {isFieldAvailable(info.reference_url) && (
            <a
              href={info.reference_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#d4dfd0] px-3 py-1.5 text-xs font-medium text-[#166534] transition-colors hover:bg-[#dcfce7]/50 dark:border-[#1c3a29] dark:text-[#4ade80] dark:hover:bg-[#11291c]"
            >
              External Reference
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          {BOTANICAL_SECTIONS.map(({ key, label, icon: Icon }) => {
            const available = isFieldAvailable(info[key])
            return (
              <div
                key={key}
                className="rounded-xl border border-[#e2e8de] bg-[#f8faf5] p-4 dark:border-[#1c3a29] dark:bg-[#07140d]"
              >
                <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-[#166534] uppercase dark:text-[#4ade80]">
                  <Icon className="h-4 w-4" />
                  {label}
                </div>
                <p
                  className={`mt-2 text-sm leading-relaxed ${
                    available
                      ? 'text-[#172B20] dark:text-[#eef6f0]'
                      : 'italic text-[#64748B] dark:text-[#94a99c]'
                  }`}
                >
                  {formatBotanicalField(info[key])}
                </p>
              </div>
            )
          })}
        </div>

        <div className="mt-5 flex justify-end">
          <Link
            to={`/plants/${encodeURIComponent(result.predicted_plant)}`}
            className="text-xs font-semibold text-[#166534] hover:underline dark:text-[#4ade80]"
          >
            Open dedicated encyclopedia page →
          </Link>
        </div>
        </div>
      )}
    </motion.div>
  )
}
