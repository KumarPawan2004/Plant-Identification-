import { Loader2, ScanLine } from 'lucide-react'

export function Loader({ label = 'Loading...', className = '' }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex flex-col items-center justify-center gap-3 py-10 text-center ${className}`}
    >
      <Loader2 className="h-7 w-7 animate-spin text-[#166534] dark:text-[#16A34A]" />
      <p className="text-sm font-medium text-[#64748B] dark:text-[#94a99c]">
        {label}
      </p>
    </div>
  )
}

export function ScanningIndicator({ statusText = 'Analyzing leaf features with Optimized CNN...' }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col items-center justify-center gap-4 rounded-2xl border border-[#dcfce7] bg-[#f8faf5] p-8 text-center dark:border-[#1c3a29] dark:bg-[#0c1f15]"
    >
      <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
        <ScanLine className="h-8 w-8 animate-pulse" />
      </div>
      <div>
        <p className="text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
          Running Model Inference
        </p>
        <p className="mt-1 text-sm text-[#64748B] dark:text-[#94a99c]">
          {statusText}
        </p>
      </div>
      <div className="h-1.5 w-48 overflow-hidden rounded-full bg-[#e2e8de] dark:bg-[#1c3a29]">
        <div className="h-full w-1/2 animate-pulse rounded-full bg-[#16A34A]" />
      </div>
    </div>
  )
}

export function PlantCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-2xl border border-[#e2e8de] bg-white p-4 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
      <div className="h-44 w-full animate-pulse rounded-xl bg-[#f1f5ed] dark:bg-[#11291c]" />
      <div className="mt-4 space-y-2.5">
        <div className="h-5 w-2/3 animate-pulse rounded bg-[#f1f5ed] dark:bg-[#11291c]" />
        <div className="h-3.5 w-1/2 animate-pulse rounded bg-[#f1f5ed] dark:bg-[#11291c]" />
        <div className="h-3.5 w-full animate-pulse rounded bg-[#f1f5ed] dark:bg-[#11291c]" />
        <div className="h-3.5 w-4/5 animate-pulse rounded bg-[#f1f5ed] dark:bg-[#11291c]" />
      </div>
    </div>
  )
}

export default Loader
