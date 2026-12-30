import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import BotanicalVisual from '../common/BotanicalVisual'
import {
  formatBotanicalField,
  getPlantDisplayTitle,
  isFieldAvailable,
} from '../../utils/plantFormatting'

export default function PlantCard({ plant }) {
  const title = getPlantDisplayTitle(plant)
  const hasScientific = isFieldAvailable(plant.scientific_name)
  const hasDescription = isFieldAvailable(plant.description)

  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-[#e2e8de] bg-white shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:border-[#16A34A]/50 hover:shadow-md dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:hover:border-[#4ade80]/50">
      <Link
        to={`/plants/${encodeURIComponent(plant.class_name)}`}
        className="block focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#16A34A]"
      >
        <BotanicalVisual
          imageUrl={plant.image_url}
          className={plant.class_name}
          family={plant.family}
          alt={`${title} medicinal plant`}
          aspectClass="h-44"
        />
      </Link>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-editorial text-xl font-semibold text-[#052E16] dark:text-[#eef6f0]">
            {title}
          </h3>
          {isFieldAvailable(plant.family) && (
            <span className="shrink-0 rounded-full bg-[#dcfce7] px-2.5 py-0.5 text-[11px] font-medium text-[#166534] dark:bg-[#11291c] dark:text-[#86efac]">
              {plant.family}
            </span>
          )}
        </div>

        <p
          className={`mt-1 text-xs ${
            hasScientific
              ? 'italic text-[#64748B] dark:text-[#94a99c]'
              : 'text-[#64748B]/80 dark:text-[#94a99c]/80'
          }`}
        >
          {hasScientific ? plant.scientific_name : `Class: ${plant.class_name}`}
        </p>

        <p
          className={`mt-3 line-clamp-3 flex-1 text-sm leading-relaxed ${
            hasDescription
              ? 'text-[#172B20]/85 dark:text-[#eef6f0]/85'
              : 'italic text-[#64748B] dark:text-[#94a99c]'
          }`}
        >
          {formatBotanicalField(plant.description)}
        </p>

        <div className="mt-4 flex items-center justify-between border-t border-[#e2e8de] pt-3.5 dark:border-[#1c3a29]">
          <span className="font-mono text-[11px] text-[#64748B] dark:text-[#94a99c]">
            {plant.class_name}
          </span>
          <Link
            to={`/plants/${encodeURIComponent(plant.class_name)}`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-[#166534] transition-colors group-hover:text-[#16A34A] dark:text-[#4ade80]"
          >
            View Details
            <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
          </Link>
        </div>
      </div>
    </article>
  )
}
