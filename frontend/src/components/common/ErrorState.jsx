import { AlertTriangle, RotateCcw } from 'lucide-react'
import Button from './Button'

export default function ErrorState({
  title = 'Unable to load data',
  message = 'Please verify that the backend server is running and try again.',
  onRetry,
  actionLabel = 'Try Again',
  secondaryAction,
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center rounded-2xl border border-rose-200 bg-rose-50/70 px-6 py-10 text-center dark:border-rose-900/60 dark:bg-rose-950/25"
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300">
        <AlertTriangle className="h-6 w-6" />
      </div>
      <h3 className="mt-4 font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
        {title}
      </h3>
      <p className="mt-1.5 max-w-md text-sm text-[#64748B] dark:text-[#94a99c]">
        {message}
      </p>
      <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
        {onRetry && (
          <Button variant="secondary" size="sm" onClick={onRetry}>
            <RotateCcw className="h-4 w-4" />
            {actionLabel}
          </Button>
        )}
        {secondaryAction}
      </div>
    </div>
  )
}
