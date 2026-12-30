import PlantCard from './PlantCard'
import { PlantCardSkeleton } from '../common/Loader'

export default function PlantGrid({ plants = [], loading = false, skeletonCount = 8 }) {
  if (loading) {
    return (
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {Array.from({ length: skeletonCount }).map((_, idx) => (
          <PlantCardSkeleton key={idx} />
        ))}
      </div>
    )
  }

  return (
    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {plants.map((plant) => (
        <PlantCard key={plant.class_name} plant={plant} />
      ))}
    </div>
  )
}
