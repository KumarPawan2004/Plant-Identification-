import { Link } from 'react-router-dom'
import { Database, Leaf, ShieldCheck } from 'lucide-react'

export default function Footer() {
  return (
    <footer className="mt-auto border-t border-[#e2e8de] bg-white/80 dark:border-[#1c3a29] dark:bg-[#05100a]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <Link to="/" className="inline-flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#052E16] text-[#DCFCE7] dark:bg-[#16A34A] dark:text-[#052E16]">
                <Leaf className="h-5 w-5" />
              </span>
              <span className="font-editorial text-xl font-bold text-[#052E16] dark:text-[#eef6f0]">
                PlantID
              </span>
            </Link>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
              Discover Nature Through Artificial Intelligence. An educational full-stack
              plant identification platform pairing a custom Keras CNN classifier with
              structured botanical records in Supabase PostgreSQL.
            </p>
            <div className="mt-4 flex flex-wrap gap-3 text-xs text-[#64748B] dark:text-[#94a99c]">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#e2e8de] px-3 py-1 dark:border-[#1c3a29]">
                <ShieldCheck className="h-3.5 w-3.5 text-[#16A34A]" />
                90 Supported Classes
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#e2e8de] px-3 py-1 dark:border-[#1c3a29]">
                <Database className="h-3.5 w-3.5 text-[#16A34A]" />
                Supabase PostgreSQL
              </span>
            </div>
          </div>

          <div>
            <h3 className="text-xs font-semibold tracking-wider text-[#172B20] uppercase dark:text-[#eef6f0]">
              Navigation
            </h3>
            <ul className="mt-3.5 space-y-2.5 text-sm">
              <li>
                <Link
                  to="/"
                  className="text-[#64748B] transition-colors hover:text-[#166534] dark:text-[#94a99c] dark:hover:text-[#4ade80]"
                >
                  Home
                </Link>
              </li>
              <li>
                <Link
                  to="/identify"
                  className="text-[#64748B] transition-colors hover:text-[#166534] dark:text-[#94a99c] dark:hover:text-[#4ade80]"
                >
                  Identify Plant
                </Link>
              </li>
              <li>
                <Link
                  to="/plants"
                  className="text-[#64748B] transition-colors hover:text-[#166534] dark:text-[#94a99c] dark:hover:text-[#4ade80]"
                >
                  Plant Encyclopedia
                </Link>
              </li>
              <li>
                <Link
                  to="/model-performance"
                  className="text-[#64748B] transition-colors hover:text-[#166534] dark:text-[#94a99c] dark:hover:text-[#4ade80]"
                >
                  Model Performance
                </Link>
              </li>
              <li>
                <Link
                  to="/about"
                  className="text-[#64748B] transition-colors hover:text-[#166534] dark:text-[#94a99c] dark:hover:text-[#4ade80]"
                >
                  About Project
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold tracking-wider text-[#172B20] uppercase dark:text-[#eef6f0]">
              Safety & Scope
            </h3>
            <p className="mt-3.5 text-xs leading-relaxed text-[#64748B] dark:text-[#94a99c]">
              Closed-set 90-class classifier (medicinal, horticultural, and food crops)
              for educational reference only. Predictions may be incorrect and must never
              be used to verify edibility or medicinal safety.
            </p>
            <p className="mt-3 text-xs font-medium text-[#172B20] dark:text-[#eef6f0]">
              Developer: Pawan Kumar
            </p>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-3 border-t border-[#e2e8de] pt-6 text-xs text-[#64748B] sm:flex-row sm:items-center dark:border-[#1c3a29] dark:text-[#94a99c]">
          <p>PlantID — AI-Powered Plant Identification</p>
          <p>Built with React, Tailwind CSS, FastAPI, TensorFlow/Keras & PostgreSQL</p>
        </div>
      </div>
    </footer>
  )
}
