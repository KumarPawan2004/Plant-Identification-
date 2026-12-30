import {
  AlertTriangle,
  ArrowDown,
  ArrowRight,
  Brain,
  CheckCircle2,
  Cpu,
  Database,
  Layers,
  Server,
  Sparkles,
  User,
} from 'lucide-react'
import Button from '../components/common/Button'
import { usePageTitle } from '../hooks/usePageTitle'
import { DATASET_STATS, MODEL_COMPARISON } from '../utils/mlMetrics'

const ARCHITECTURE_STEPS = [
  {
    title: 'React Frontend',
    detail: 'Vite + Tailwind CSS v4 + Axios',
    icon: Sparkles,
  },
  {
    title: 'FastAPI Backend',
    detail: 'Image validation & REST routing',
    icon: Server,
  },
  {
    title: 'Keras Prediction Engine',
    detail: '128×128 pad-resize + Optimized CNN',
    icon: Brain,
  },
  {
    title: 'Supabase PostgreSQL',
    detail: 'Psycopg 3 botanical lookup',
    icon: Database,
  },
  {
    title: 'Combined Response',
    detail: 'Top-3 predictions + plant profile',
    icon: CheckCircle2,
  },
]

const OBJECTIVES = [
  'Classify 90 plant classes (medicinal, horticultural, and food crops) using Model 4 V4 — Enhanced CNN.',
  'Ensure training-inference preprocessing parity (aspect-ratio-preserving 160×160 RGB padding in [0, 255] without duplicate normalization).',
  'Apply confidence-based prediction tiers (≥ 85% high, 60–84.99% medium, < 60% low) from confidence_config_v4.json.',
  'Combine CNN predictions with structured relational botanical records in Supabase PostgreSQL.',
]

const LIMITATIONS = [
  'Closed-set classifier: trained strictly on 90 predefined plant classes; unrelated objects or unsupported flora are still mapped to the nearest class.',
  'Non-plant rejection is not verified (non_plant_rejection_verified = false in confidence_config_v4.json).',
  'Model confidence scores are softmax probabilities, not calibrated guarantees of correctness.',
  'Some botanical records in public.plants (including newly added classes) contain NULL fields until verified with authoritative references.',
  'Per-class evaluation artifacts (90×90 confusion matrix, precision/recall/F1) and epoch history curves are not yet exported to results/.',
]

const FUTURE_IMPROVEMENTS = [
  'Export full test-split evaluation metrics, 90×90 confusion matrix, and per-class precision/recall reports.',
  'Populate and peer-review remaining botanical metadata fields across all 90 plant records.',
  'Add verified non-plant / out-of-distribution rejection.',
  'Introduce rate limiting, server-side request size caps, and automated CI regression tests.',
]

export default function About() {
  usePageTitle(
    'About Project',
    'Architecture, methodology, dataset summary, limitations, and developer profile for PlantID.'
  )

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="max-w-3xl">
        <h1 className="font-editorial text-3xl font-bold tracking-tight text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
          About PlantID
        </h1>
        <p className="mt-3 text-base leading-relaxed text-[#64748B] dark:text-[#94a99c]">
          PlantID — Discover Nature Through Artificial Intelligence is a full-stack
          plant identification web application connecting a custom TensorFlow/Keras
          convolutional neural network (Model 4 V4, 90 classes) with FastAPI, React, and
          Supabase PostgreSQL.
        </p>
      </div>

      {/* Problem & Objectives */}
      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h2 className="font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Problem Statement
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            Manual identification of medicinal plants often requires specialized
            botanical expertise because many species share similar leaf silhouettes,
            venation patterns, and regional common names. Misidentification can lead to
            ineffective or unsafe traditional preparations. PlantID assists visual
            screening by pairing deep-learning leaf classification with structured
            botanical documentation and clear safety notices.
          </p>
        </div>

        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h2 className="font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Project Objectives
          </h2>
          <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            {OBJECTIVES.map((item) => (
              <li key={item} className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* System Architecture Diagram */}
      <section className="mt-10 rounded-3xl border border-[#e2e8de] bg-white p-6 sm:p-8 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-[#166534] uppercase dark:text-[#4ade80]">
          <Layers className="h-4 w-4" />
          System Architecture
        </div>
        <h2 className="mt-2 font-editorial text-2xl font-bold text-[#052E16] dark:text-[#eef6f0]">
          End-to-End Inference & Database Pipeline
        </h2>

        <div className="mt-6 flex flex-col items-stretch gap-3 lg:flex-row lg:items-center lg:justify-between">
          {ARCHITECTURE_STEPS.map((node, index) => {
            const Icon = node.icon
            return (
              <div
                key={node.title}
                className="flex flex-col items-center gap-3 lg:flex-row"
              >
                <div className="w-full rounded-2xl border border-[#d4dfd0] bg-[#f8faf5] p-4 text-center lg:w-44 dark:border-[#1c3a29] dark:bg-[#07140d]">
                  <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-xl bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <p className="mt-3 text-xs font-bold text-[#052E16] dark:text-[#eef6f0]">
                    {node.title}
                  </p>
                  <p className="mt-1 text-[11px] text-[#64748B] dark:text-[#94a99c]">
                    {node.detail}
                  </p>
                </div>

                {index < ARCHITECTURE_STEPS.length - 1 && (
                  <>
                    <ArrowDown className="h-4 w-4 shrink-0 text-[#16A34A] lg:hidden" />
                    <ArrowRight className="hidden h-4 w-4 shrink-0 text-[#16A34A] lg:block" />
                  </>
                )}
              </div>
            )
          })}
        </div>
      </section>

      {/* Dataset & CNN Methodology */}
      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
            <Cpu className="h-4 w-4 text-[#16A34A]" />
            Dataset & Preprocessing Methodology
          </div>
          <p className="mt-3 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            Model 4 V4 supports {DATASET_STATS.totalClasses} plant classes spanning
            medicinal plants, horticultural species, and food crops (expanded from the
            original V1 dataset of {DATASET_STATS.v1TotalClasses} classes /{' '}
            {DATASET_STATS.totalImages.toLocaleString()} RGB JPEG images).
          </p>
          <p className="mt-3 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            During inference, FastAPI validates image bytes, applies EXIF orientation
            correction, converts to RGB, and passes the image to{' '}
            <code className="rounded bg-[#f1f5ed] px-1.5 py-0.5 font-mono text-xs dark:bg-[#07140d]">
              utils/preprocessing.py
            </code>
            , which pad-resizes to 160×160 while preserving aspect ratio.
          </p>
        </div>

        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
            <Brain className="h-4 w-4 text-[#16A34A]" />
            CNN Model Development
          </div>
          <p className="mt-3 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            Four convolutional neural network architectures were trained using
            TensorFlow and the Keras Sequential API:
          </p>
          <ul className="mt-3 space-y-1.5 text-xs text-[#64748B] dark:text-[#94a99c]">
            {MODEL_COMPARISON.map((m) => (
              <li key={m.id} className="flex items-center justify-between">
                <span className={m.selected ? 'font-semibold text-[#166534] dark:text-[#4ade80]' : ''}>
                  • {m.name} {m.selected ? '(Selected)' : ''}
                </span>
                <span className="font-mono">
                  {m.validationAccuracy.toFixed(2)}% / {m.validationLoss.toFixed(4)}
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-4">
            <Button to="/model-performance" variant="secondary" size="sm">
              Explore Performance Dashboard
            </Button>
          </div>
        </div>
      </section>

      {/* Limitations & Future Work */}
      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
            <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            Known Project Limitations
          </div>
          <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            {LIMITATIONS.map((item) => (
              <li key={item}>• {item}</li>
            ))}
          </ul>
        </div>

        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
            <Sparkles className="h-4 w-4 text-[#16A34A]" />
            Future Improvements
          </div>
          <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[#64748B] dark:text-[#94a99c]">
            {FUTURE_IMPROVEMENTS.map((item) => (
              <li key={item}>• {item}</li>
            ))}
          </ul>
        </div>
      </section>

      {/* Developer Card */}
      <section className="mt-10 rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
              <User className="h-6 w-6" />
            </div>
            <div>
              <p className="text-xs font-semibold tracking-wider text-[#64748B] uppercase dark:text-[#94a99c]">
                Developer
              </p>
              <h2 className="font-editorial text-xl font-bold text-[#052E16] dark:text-[#eef6f0]">
                Pawan Kumar
              </h2>
              <p className="text-sm text-[#64748B] dark:text-[#94a99c]">
                Software Developer
              </p>
            </div>
          </div>

          <Button to="/identify" variant="primary" size="md">
            Try Plant Identification
          </Button>
        </div>
      </section>
    </div>
  )
}
