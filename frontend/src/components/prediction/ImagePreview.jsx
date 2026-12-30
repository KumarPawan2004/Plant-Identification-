import { useRef } from 'react'
import { RefreshCw, RotateCcw, ScanSearch, Trash2 } from 'lucide-react'
import Button from '../common/Button'
import { validateImageFile } from './ImageUpload'

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function ImagePreview({
  file,
  previewUrl,
  isLoading,
  onReplace,
  onValidationError,
  onRemove,
  onReset,
  onPredict,
  hasResult,
}) {
  const replaceInputRef = useRef(null)

  const handleReplaceChange = (event) => {
    const nextFile = event.target.files?.[0]
    event.target.value = ''
    if (!nextFile) return
    const error = validateImageFile(nextFile)
    if (error) {
      onValidationError?.(error)
      return
    }
    onReplace?.(nextFile)
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-[#e2e8de] bg-white shadow-xs dark:border-[#1c3a29] dark:bg-[#0c1f15]">
      <input
        ref={replaceInputRef}
        type="file"
        accept=".jpg,.jpeg,.png,image/jpeg,image/png"
        disabled={isLoading}
        className="sr-only"
        onChange={handleReplaceChange}
      />

      <div className="relative flex max-h-[380px] min-h-[240px] items-center justify-center bg-[#f1f5ed] p-4 dark:bg-[#07140d]">
        <img
          src={previewUrl}
          alt="Selected plant preview"
          className="max-h-[340px] w-auto rounded-xl object-contain shadow-sm"
        />
      </div>

      <div className="border-t border-[#e2e8de] p-5 dark:border-[#1c3a29]">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#64748B] dark:text-[#94a99c]">
          <span className="truncate font-medium text-[#172B20] dark:text-[#eef6f0]">
            {file?.name || 'Selected image'}
          </span>
          <span>
            {file?.type === 'image/png' ? 'PNG' : 'JPEG'} · {formatBytes(file?.size)}
          </span>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2.5">
          <Button
            variant="primary"
            onClick={onPredict}
            disabled={isLoading}
            className="flex-1 sm:flex-none"
          >
            <ScanSearch className="h-4 w-4" />
            {isLoading ? 'Identifying...' : hasResult ? 'Re-run Identification' : 'Identify Plant'}
          </Button>

          <Button
            variant="secondary"
            size="md"
            disabled={isLoading}
            onClick={() => replaceInputRef.current?.click()}
          >
            <RefreshCw className="h-4 w-4" />
            Replace
          </Button>

          <Button
            variant="secondary"
            size="md"
            disabled={isLoading}
            onClick={onRemove}
          >
            <Trash2 className="h-4 w-4" />
            Remove
          </Button>

          <Button
            variant="ghost"
            size="md"
            disabled={isLoading}
            onClick={onReset}
          >
            <RotateCcw className="h-4 w-4" />
            Reset
          </Button>
        </div>
      </div>
    </div>
  )
}
