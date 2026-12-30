import { SearchX } from 'lucide-react'
import Button from './Button'

export default function EmptyState({
  icon: Icon = SearchX,
  title = 'No matching records found',
  description = 'Try clearing your search query or adjusting the active filters.',
  actionLabel,
  onAction,
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#d4dfd0] bg-white/60 px-6 py-12 text-center dark:border-[#1c3a29] dark:bg-[#0c1f15]/60">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="mt-4 font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
        {title}
      </h3>
      <p className="mt-1.5 max-w-md text-sm text-[#64748B] dark:text-[#94a99c]">
        {description}
      </p>
      {actionLabel && onAction && (
        <Button variant="secondary" size="sm" onClick={onAction} className="mt-5">
          {actionLabel}
        </Button>
      )}
    </div>
  )
}
