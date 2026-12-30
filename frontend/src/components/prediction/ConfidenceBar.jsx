import { motion } from 'framer-motion'
import { getConfidenceProfile } from '../../utils/confidence'

export default function ConfidenceBar({
  confidence,
  confidenceLevel,
  highThreshold = 0.85,
  lowThreshold = 0.6,
}) {
  const numeric = Math.max(0, Math.min(100, Number(confidence) || 0))
  const profile = getConfidenceProfile(numeric, {
    confidenceLevel,
    highThreshold,
    lowThreshold,
  })
  const highPct = Math.round(highThreshold * 100)
  const lowPct = Math.round(lowThreshold * 100)

  return (
    <div className="rounded-xl border border-[#e2e8de] bg-[#f8faf5] p-4 dark:border-[#1c3a29] dark:bg-[#07140d]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span
          className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${profile.badgeClasses}`}
        >
          {profile.label}
        </span>
        <span className={`text-2xl font-bold tabular-nums ${profile.accentText}`}>
          {numeric.toFixed(2)}%
        </span>
      </div>

      <div
        className="mt-3 h-3 w-full overflow-hidden rounded-full bg-[#e2e8de] dark:bg-[#1c3a29]"
        role="progressbar"
        aria-valuenow={Math.round(numeric)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Model confidence percentage"
      >
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${numeric}%` }}
          transition={{ duration: 0.65, ease: 'easeOut' }}
          className={`h-full rounded-full ${profile.barClasses}`}
        />
      </div>

      <p className="mt-2.5 text-xs leading-relaxed text-[#64748B] dark:text-[#94a99c]">
        {profile.guidance}{' '}
        <span className="font-medium">
          Thresholds (≥{highPct}% high, {lowPct}–{highPct - 1}% medium, &lt;{lowPct}% low)
          are configured in confidence_config_v4.json and are provisional guidance, not
          scientifically validated safety thresholds.
        </span>
      </p>
    </div>
  )
}
