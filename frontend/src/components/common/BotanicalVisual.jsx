import { useState } from 'react'
import { Leaf, Sprout } from 'lucide-react'
import { formatClassLabel } from '../../utils/plantFormatting'

const ACCENT_THEMES = [
  'from-[#eef7f0] to-[#dcfce7] dark:from-[#0f291b] dark:to-[#133824]',
  'from-[#f1f6ec] to-[#e2f2d8] dark:from-[#0d2419] dark:to-[#163626]',
  'from-[#eaf5ee] to-[#d6f5e3] dark:from-[#0b2317] dark:to-[#123322]',
  'from-[#f3f7ee] to-[#e6f4dc] dark:from-[#10261b] dark:to-[#193b29]',
]

function pickTheme(seed = '') {
  let hash = 0
  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash * 31 + seed.charCodeAt(i)) % ACCENT_THEMES.length
  }
  return ACCENT_THEMES[Math.abs(hash) % ACCENT_THEMES.length]
}

export default function BotanicalVisual({
  imageUrl,
  className: plantClass,
  alt,
  family,
  aspectClass = 'h-48',
}) {
  const [failed, setFailed] = useState(false)
  const displayName = formatClassLabel(plantClass)
  const gradient = pickTheme(plantClass || '')

  if (imageUrl && !failed) {
    return (
      <div
        className={`relative w-full overflow-hidden bg-[#f1f5ed] dark:bg-[#11291c] ${aspectClass}`}
      >
        <img
          src={imageUrl}
          alt={alt || `${displayName} botanical photograph`}
          loading="lazy"
          onError={() => setFailed(true)}
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
      </div>
    )
  }

  return (
    <div
      className={`relative flex w-full flex-col justify-between overflow-hidden bg-gradient-to-br p-4 ${gradient} ${aspectClass}`}
    >
      <div className="flex items-center justify-between">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-white/80 px-2.5 py-1 text-[11px] font-medium text-[#166534] backdrop-blur-xs dark:bg-[#052E16]/75 dark:text-[#86efac]">
          <Sprout className="h-3 w-3" />
          {family || 'Medicinal Flora'}
        </span>
        <span className="text-[11px] font-mono text-[#172B20]/55 dark:text-[#eef6f0]/55">
          {plantClass}
        </span>
      </div>

      <div className="pointer-events-none absolute -right-5 -bottom-6 opacity-15 dark:opacity-20">
        <Leaf className="h-36 w-36 rotate-[-18deg] text-[#166534] dark:text-[#4ade80]" />
      </div>

      <div className="relative z-10 flex items-end justify-between">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/85 text-[#166534] shadow-xs dark:bg-[#052E16]/80 dark:text-[#4ade80]">
          <Leaf className="h-5 w-5" />
        </div>
        <span className="text-[11px] font-medium text-[#172B20]/65 dark:text-[#eef6f0]/65">
          Specimen Profile
        </span>
      </div>
    </div>
  )
}
