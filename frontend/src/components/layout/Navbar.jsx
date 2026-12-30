import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { Leaf, Menu, X } from 'lucide-react'

const NAV_ITEMS = [
  { to: '/', label: 'Home', end: true },
  { to: '/identify', label: 'Identify Plant' },
  { to: '/plants', label: 'Plant Encyclopedia' },
  { to: '/model-performance', label: 'Model Performance' },
  { to: '/about', label: 'About' },
]

export default function Navbar({ health }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  const healthMeta =
    health?.status === 'healthy'
      ? {
          dot: 'bg-emerald-500',
          label: 'API Online',
          title: 'FastAPI model and Supabase database connected',
        }
      : health?.status === 'degraded'
        ? {
            dot: 'bg-amber-500',
            label: 'AI Online (DB Offline)',
            title: 'FastAPI AI prediction is online; Supabase PostgreSQL database is unreachable',
          }
      : health?.status === 'checking'
        ? {
            dot: 'bg-amber-400 animate-pulse',
            label: 'Checking API',
            title: 'Checking backend health status',
          }
        : {
            dot: 'bg-rose-500',
            label: 'API Offline',
            title: 'Backend server unreachable at configured API URL',
          }

  return (
    <header className="sticky top-0 z-40 border-b border-[#e2e8de]/90 bg-[#f8faf5]/90 backdrop-blur-md dark:border-[#1c3a29]/90 dark:bg-[#07140d]/90">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8"
      >
        <div className="flex items-center gap-3">
          <Link
            to="/"
            className="group flex items-center gap-2.5 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#16A34A]"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#052E16] text-[#DCFCE7] shadow-xs transition-transform group-hover:scale-105 dark:bg-[#16A34A] dark:text-[#052E16]">
              <Leaf className="h-5 w-5" />
            </span>
            <span className="flex flex-col">
              <span className="font-editorial text-lg font-bold tracking-tight text-[#052E16] dark:text-[#eef6f0]">
                PlantID
              </span>
              <span className="hidden text-[10px] font-medium tracking-wider text-[#64748B] uppercase sm:block dark:text-[#94a99c]">
                Botanical AI
              </span>
            </span>
          </Link>

          <button
            type="button"
            onClick={() => health?.refreshHealth?.()}
            title={healthMeta.title}
            className="hidden items-center gap-1.5 rounded-full border border-[#e2e8de] bg-white px-2.5 py-1 text-[11px] font-medium text-[#64748B] transition-colors hover:text-[#172B20] lg:inline-flex dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:text-[#94a99c] dark:hover:text-[#eef6f0] cursor-pointer"
          >
            <span className={`h-2 w-2 rounded-full ${healthMeta.dot}`} />
            {healthMeta.label}
          </button>
        </div>

        <ul className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => (
            <li key={item.to}>
              <NavLink
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `rounded-xl px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#16A34A] ${
                    isActive
                      ? 'bg-[#dcfce7] text-[#052E16] dark:bg-[#11291c] dark:text-[#86efac]'
                      : 'text-[#64748B] hover:bg-[#f1f5ed] hover:text-[#172B20] dark:text-[#94a99c] dark:hover:bg-[#0c1f15] dark:hover:text-[#eef6f0]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            </li>
          ))}
        </ul>

        <div className="flex items-center gap-2.5 md:hidden">
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-[#e2e8de] bg-white text-[#172B20] md:hidden cursor-pointer"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </nav>

      {mobileOpen && (
        <div
          id="mobile-navigation"
          className="border-t border-[#e2e8de] bg-[#f8faf5] px-4 py-4 md:hidden dark:border-[#1c3a29] dark:bg-[#07140d]"
        >
          <ul className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `block rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-[#dcfce7] text-[#052E16] dark:bg-[#11291c] dark:text-[#86efac]'
                        : 'text-[#64748B] hover:bg-[#f1f5ed] hover:text-[#172B20] dark:text-[#94a99c] dark:hover:bg-[#0c1f15] dark:hover:text-[#eef6f0]'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-center justify-between border-t border-[#e2e8de] pt-3">
            <span className="inline-flex items-center gap-2 text-xs text-[#64748B]">
              <span className={`h-2 w-2 rounded-full ${healthMeta.dot}`} />
              {healthMeta.label}
            </span>
          </div>
        </div>
      )}
    </header>
  )
}
