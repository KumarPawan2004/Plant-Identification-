export function getConfidenceProfile(confidence, options = {}) {
  const value = Number(confidence) || 0
  const highPct = (options.highThreshold ?? 0.85) * 100
  const lowPct = (options.lowThreshold ?? 0.6) * 100
  const level = options.confidenceLevel

  if (level === 'high' || (!level && value >= highPct)) {
    return {
      tier: 'high',
      label: 'High Model Confidence',
      shortLabel: `High (≥ ${highPct.toFixed(0)}%)`,
      guidance:
        'The model assigned a strong score to this class. Confidence is a model score, not a guarantee of botanical identity.',
      badgeClasses:
        'bg-emerald-100 text-emerald-900 border-emerald-300 dark:bg-emerald-950/70 dark:text-emerald-200 dark:border-emerald-800',
      barClasses: 'bg-emerald-600 dark:bg-emerald-500',
      accentText: 'text-emerald-700 dark:text-emerald-400',
    }
  }

  if (level === 'medium' || (!level && value >= lowPct)) {
    return {
      tier: 'moderate',
      label: 'Medium Model Confidence',
      shortLabel: `Medium (${lowPct.toFixed(0)}–${(highPct - 0.01).toFixed(0)}%)`,
      guidance:
        'Visual features overlap with other candidate classes. Inspect the top three predictions and verify with a clearer leaf photo.',
      badgeClasses:
        'bg-amber-100 text-amber-900 border-amber-300 dark:bg-amber-950/70 dark:text-amber-200 dark:border-amber-800',
      barClasses: 'bg-amber-500 dark:bg-amber-400',
      accentText: 'text-amber-700 dark:text-amber-400',
    }
  }

  return {
    tier: 'low',
    label: 'Low Model Confidence',
    shortLabel: `Low (< ${lowPct.toFixed(0)}%)`,
    guidance:
      'Low model score. The subject may have poor lighting, occlusion, or belong outside the supported plant classes.',
    badgeClasses:
      'bg-rose-100 text-rose-900 border-rose-300 dark:bg-rose-950/70 dark:text-rose-200 dark:border-rose-800',
    barClasses: 'bg-rose-600 dark:bg-rose-500',
    accentText: 'text-rose-700 dark:text-rose-400',
  }
}

export const SAFETY_NOTICE_TEXT =
  'AI-based plant identification may be incorrect. Do not consume or use a plant medicinally based solely on this prediction. Consult a qualified expert.'
