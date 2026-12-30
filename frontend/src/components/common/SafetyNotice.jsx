import { ShieldAlert } from 'lucide-react'
import { SAFETY_NOTICE_TEXT } from '../../utils/confidence'

export default function SafetyNotice({ message = SAFETY_NOTICE_TEXT, compact = false }) {
  return (
    <div
      role="note"
      aria-label="Safety Notice"
      className={`flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/90 text-amber-950 dark:border-amber-900/60 dark:bg-amber-950/35 dark:text-amber-100 ${
        compact ? 'p-3.5 text-xs' : 'p-4 text-sm'
      }`}
    >
      <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700 dark:text-amber-400" />
      <div className="leading-relaxed">
        <span className="font-semibold">Safety & Clinical Disclaimer: </span>
        {message}
      </div>
    </div>
  )
}
