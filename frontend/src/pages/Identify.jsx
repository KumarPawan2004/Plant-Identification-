import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Clock, Info, Trash2, X } from 'lucide-react'
import ImageUpload from '../components/prediction/ImageUpload'
import ImagePreview from '../components/prediction/ImagePreview'
import PredictionResult from '../components/prediction/PredictionResult'
import ErrorState from '../components/common/ErrorState'
import { ScanningIndicator } from '../components/common/Loader'
import { getApiErrorMessage, predictPlant } from '../services/api'
import { usePredictionHistory } from '../hooks/usePredictionHistory'
import { useToast } from '../context/ToastContext'
import { usePageTitle } from '../hooks/usePageTitle'
import { formatClassLabel } from '../utils/plantFormatting'

export default function Identify() {
  usePageTitle(
    'Identify Plant',
    'Upload a plant leaf photograph for Model 4 V2 CNN classification and Supabase botanical details.'
  )

  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [isPredicting, setIsPredicting] = useState(false)
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState(null)

  const abortRef = useRef(null)
  const previewUrlRef = useRef(null)
  const { history, addHistoryEntry, removeHistoryEntry, clearHistory } =
    usePredictionHistory()
  const { addToast } = useToast()

  const revokeCurrentPreview = () => {
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current)
      previewUrlRef.current = null
    }
  }

  useEffect(() => {
    return () => {
      abortRef.current?.abort()
      revokeCurrentPreview()
    }
  }, [])

  const handleFileSelect = (file) => {
    abortRef.current?.abort()
    revokeCurrentPreview()
    const nextUrl = URL.createObjectURL(file)
    previewUrlRef.current = nextUrl
    setSelectedFile(file)
    setPreviewUrl(nextUrl)
    setResult(null)
    setErrorMsg(null)
  }

  const handleValidationError = (message) => {
    setErrorMsg(message)
    addToast({
      type: 'error',
      title: 'Invalid image',
      message,
    })
  }

  const handleClearSelection = () => {
    if (isPredicting) return
    abortRef.current?.abort()
    revokeCurrentPreview()
    setSelectedFile(null)
    setPreviewUrl(null)
    setResult(null)
    setErrorMsg(null)
  }

  const handlePredict = async () => {
    if (!selectedFile || isPredicting) return

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setIsPredicting(true)
    setErrorMsg(null)

    try {
      const data = await predictPlant(selectedFile, {
        signal: controller.signal,
      })
      setResult(data)
      addHistoryEntry(data)
      if (data.is_supported_plant === false) {
        addToast({
          type: 'error',
          title: 'Specimen not recognized',
          message:
            data.rejection_reason === 'non_plant_or_unrelated'
              ? 'Image appears to be non-plant or unrelated.'
              : 'Image fell outside supported plant confidence/similarity thresholds.',
        })
      } else {
        addToast({
          type: 'success',
          title: 'Identification complete',
          message: `Predicted ${formatClassLabel(data.predicted_plant)} (${Number(data.confidence).toFixed(2)}%)`,
        })
      }
    } catch (error) {
      if (error?.code === 'ERR_CANCELED') return
      const message = getApiErrorMessage(error, 'Plant identification failed.')
      setErrorMsg(message)
      addToast({
        type: 'error',
        title: 'Prediction error',
        message,
      })
    } finally {
      setIsPredicting(false)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="max-w-3xl">
        <h1 className="font-editorial text-3xl font-bold tracking-tight text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
          Identify a Plant
        </h1>
        <p className="mt-2.5 text-base leading-relaxed text-[#64748B] dark:text-[#94a99c]">
          Upload a clear leaf photograph to run inference through our Model 4 V4
          Enhanced CNN and retrieve available botanical records from Supabase PostgreSQL.
        </p>
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          {!selectedFile ? (
            <ImageUpload
              onFileSelect={handleFileSelect}
              onValidationError={handleValidationError}
              disabled={isPredicting}
            />
          ) : (
            <ImagePreview
              file={selectedFile}
              previewUrl={previewUrl}
              isLoading={isPredicting}
              onReplace={handleFileSelect}
              onValidationError={handleValidationError}
              onRemove={handleClearSelection}
              onReset={handleClearSelection}
              onPredict={handlePredict}
              hasResult={Boolean(result)}
            />
          )}

          {errorMsg && (
            <ErrorState
              title="Identification could not be completed"
              message={errorMsg}
              onRetry={selectedFile ? handlePredict : undefined}
              actionLabel="Retry Inference"
            />
          )}

          {isPredicting && (
            <ScanningIndicator statusText="Preprocessing 160×160 RGB tensor and querying Supabase botanical records..." />
          )}

          {result && !isPredicting && (
            <PredictionResult
              result={result}
              previewUrl={previewUrl}
              onIdentifyAnother={handleClearSelection}
            />
          )}
        </div>

        <aside className="space-y-6 lg:col-span-4">
          <div className="rounded-2xl border border-[#e2e8de] bg-white p-5 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
              <Info className="h-4 w-4 text-[#16A34A]" />
              Photo Capture Tips
            </div>
            <ul className="mt-3 space-y-2 text-xs leading-relaxed text-[#64748B] dark:text-[#94a99c]">
              <li>• Place a single fresh leaf against a clean, contrasting background.</li>
              <li>• Ensure natural even lighting without harsh glare or shadows.</li>
              <li>• Keep the leaf flat and sharp so vein patterns are clearly visible.</li>
              <li>• Supported formats: JPEG and PNG up to 10 MB.</li>
            </ul>
          </div>

          <div className="rounded-2xl border border-[#e2e8de] bg-white p-5 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
                <Clock className="h-4 w-4 text-[#16A34A]" />
                Recent History
              </div>
              {history.length > 0 && (
                <button
                  type="button"
                  onClick={clearHistory}
                  className="inline-flex items-center gap-1 text-xs font-medium text-rose-600 hover:underline dark:text-rose-400 cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear
                </button>
              )}
            </div>
            <p className="mt-1 text-[11px] text-[#64748B] dark:text-[#94a99c]">
              Stores metadata locally only. Uploaded images are never saved.
            </p>

            {history.length === 0 ? (
              <p className="mt-4 rounded-xl border border-dashed border-[#e2e8de] p-4 text-center text-xs text-[#64748B] dark:border-[#1c3a29] dark:text-[#94a99c]">
                No identifications recorded in this browser yet.
              </p>
            ) : (
              <ul className="mt-4 space-y-2.5">
                {history.map((item) => (
                  <li
                    key={item.id}
                    className="flex items-start justify-between gap-2 rounded-xl border border-[#e2e8de] bg-[#f8faf5] p-3 dark:border-[#1c3a29] dark:bg-[#07140d]"
                  >
                    <div className="min-w-0">
                      {item.is_supported_plant === false ? (
                        <span className="block truncate text-xs font-semibold text-amber-800">
                          {item.predicted_plant || 'Unsupported / Non-Plant Input'}
                        </span>
                      ) : (
                        <Link
                          to={`/plants/${encodeURIComponent(item.predicted_plant)}`}
                          className="block truncate text-xs font-semibold text-[#172B20] hover:text-[#166534] hover:underline dark:text-[#eef6f0] dark:hover:text-[#4ade80]"
                        >
                          {item.common_name || formatClassLabel(item.predicted_plant)}
                        </Link>
                      )}
                      <p className="mt-0.5 text-[11px] text-[#64748B] dark:text-[#94a99c]">
                        {Number(item.confidence).toFixed(2)}% confidence ·{' '}
                        {new Date(item.timestamp).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeHistoryEntry(item.id)}
                      aria-label={`Remove ${item.predicted_plant} from history`}
                      className="rounded p-1 text-[#64748B] hover:bg-black/5 hover:text-[#172B20] dark:hover:bg-white/10 dark:hover:text-white cursor-pointer"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
