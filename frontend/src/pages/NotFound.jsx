import { Compass, Home, ScanSearch } from 'lucide-react'
import Button from '../components/common/Button'
import { usePageTitle } from '../hooks/usePageTitle'

export default function NotFound() {
  usePageTitle('Page Not Found')

  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center justify-center px-4 py-20 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
        <Compass className="h-8 w-8" />
      </div>
      <p className="mt-5 font-mono text-sm font-semibold text-[#166534] dark:text-[#4ade80]">
        404 · Route Not Found
      </p>
      <h1 className="mt-2 font-editorial text-3xl font-bold text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
        This botanical path does not exist
      </h1>
      <p className="mt-3 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
        The page you requested could not be found. Return to the home page, identify a
        plant image, or browse our 40-species encyclopedia.
      </p>
      <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
        <Button to="/" variant="primary">
          <Home className="h-4 w-4" />
          Back to Home
        </Button>
        <Button to="/identify" variant="secondary">
          <ScanSearch className="h-4 w-4" />
          Identify Plant
        </Button>
      </div>
    </div>
  )
}
