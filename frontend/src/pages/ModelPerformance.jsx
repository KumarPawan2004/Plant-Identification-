import {
  Activity,
  Award,
  CheckCircle2,
  Database,
  FileWarning,
  HardDrive,
  Image as ImageIcon,
  Layers,
  Scale,
} from 'lucide-react'
import {
  DatasetSplitChart,
  ModelAccuracyChart,
  ModelLossChart,
  OrientationDonutChart,
} from '../components/charts/PerformanceCharts'
import { usePageTitle } from '../hooks/usePageTitle'
import {
  ACTIVE_MODEL_INFO,
  ARTIFACT_AVAILABILITY,
  DATASET_STATS,
  MODEL_COMPARISON,
  SAMPLE_EXPERIMENT,
} from '../utils/mlMetrics'

function UnavailableMetricCard({ title, detail }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#c8d8c3] bg-[#f8faf5] p-8 text-center dark:border-[#1c3a29] dark:bg-[#07140d]">
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#e2e8de] text-[#64748B] dark:bg-[#11291c] dark:text-[#94a99c]">
        <FileWarning className="h-5 w-5" />
      </div>
      <h4 className="mt-3 font-sans text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
        {title}
      </h4>
      <p className="mt-1 max-w-md text-xs leading-relaxed text-[#64748B] dark:text-[#94a99c]">
        Evaluation data not available — {detail}
      </p>
    </div>
  )
}

export default function ModelPerformance() {
  usePageTitle(
    'Model Performance',
    'Dataset statistics, CNN model comparison, validation metrics, and evaluation transparency.'
  )

  const selectedModel = MODEL_COMPARISON.find((m) => m.selected)

  const overviewCards = [
    {
      label: 'Total Dataset Images',
      value: DATASET_STATS.totalImages.toLocaleString(),
      sub: `${DATASET_STATS.validImages.toLocaleString()} valid · ${DATASET_STATS.corruptedImages} corrupted`,
      icon: ImageIcon,
    },
    {
      label: 'Supported Classes',
      value: DATASET_STATS.totalClasses,
      sub: `Medicinal, horticultural & crops (V1: ${DATASET_STATS.v1TotalClasses})`,
      icon: Layers,
    },
    {
      label: 'Dataset Footprint',
      value: `${DATASET_STATS.datasetSizeMB} MB`,
      sub: `${DATASET_STATS.imageFormat} · ${DATASET_STATS.colorMode} color mode`,
      icon: HardDrive,
    },
    {
      label: 'Class Imbalance Ratio',
      value: DATASET_STATS.imbalanceRatio.toFixed(2),
      sub: `${DATASET_STATS.validPercentage}% valid image integrity`,
      icon: Scale,
    },
  ]

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="max-w-3xl">
        <h1 className="font-editorial text-3xl font-bold tracking-tight text-[#052E16] sm:text-4xl dark:text-[#eef6f0]">
          Model Performance & Dataset Dashboard
        </h1>
        <p className="mt-2.5 text-base leading-relaxed text-[#64748B] dark:text-[#94a99c]">
          Empirical dataset composition and validation comparison across four TensorFlow
          and Keras Sequential CNN architectures. Metrics not saved in project results are
          explicitly marked unavailable.
        </p>
      </div>

      {/* Dataset Overview */}
      <section className="mt-8" aria-labelledby="dataset-overview-heading">
        <h2
          id="dataset-overview-heading"
          className="font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]"
        >
          Dataset Overview
        </h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {overviewCards.map((card) => {
            const Icon = card.icon
            return (
              <div
                key={card.label}
                className="rounded-2xl border border-[#e2e8de] bg-white p-5 dark:border-[#1c3a29] dark:bg-[#0c1f15]"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#64748B] dark:text-[#94a99c]">
                    {card.label}
                  </span>
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#dcfce7] text-[#166534] dark:bg-[#11291c] dark:text-[#4ade80]">
                    <Icon className="h-4 w-4" />
                  </span>
                </div>
                <p className="mt-3 text-2xl font-bold text-[#052E16] dark:text-[#eef6f0]">
                  {card.value}
                </p>
                <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
                  {card.sub}
                </p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Dataset Analysis */}
      <section className="mt-10 grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Image Orientation Distribution
          </h3>
          <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
            5,595 landscape (94.11%) vs 350 portrait (5.89%) JPEG images
          </p>
          <div className="mt-4">
            <OrientationDonutChart />
          </div>
          <div className="mt-2 flex justify-center gap-6 text-xs">
            {DATASET_STATS.orientation.map((item) => (
              <div key={item.name} className="flex items-center gap-2">
                <span
                  className="h-3 w-3 rounded-full"
                  style={{ backgroundColor: item.color }}
                />
                <span className="font-medium text-[#172B20] dark:text-[#eef6f0]">
                  {item.name}: {item.count.toLocaleString()} ({item.percentage}%)
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Train / Validation / Test Split
          </h3>
          <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
            70% training (4,161) · 15% validation (892) · 15% testing (892)
          </p>
          <div className="mt-4">
            <DatasetSplitChart />
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs">
            {DATASET_STATS.splits.map((split) => (
              <div
                key={split.name}
                className="rounded-lg bg-[#f8faf5] py-2 dark:bg-[#07140d]"
              >
                <p className="font-semibold text-[#172B20] dark:text-[#eef6f0]">
                  {split.name}
                </p>
                <p className="text-[#64748B] dark:text-[#94a99c]">
                  {split.count.toLocaleString()} ({split.percentage}%)
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Selected Model Highlight */}
      {selectedModel && (
        <section className="mt-10 rounded-3xl border border-[#bbf7d0] bg-[#f0fdf4] p-6 sm:p-8 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#166534] px-3 py-1 text-xs font-semibold text-white dark:bg-[#16A34A] dark:text-[#052E16]">
                <Award className="h-3.5 w-3.5" />
                Selected Production Model
              </span>
              <h2 className="mt-3 font-editorial text-2xl font-bold text-[#052E16] sm:text-3xl dark:text-[#eef6f0]">
                {ACTIVE_MODEL_INFO.name}
              </h2>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#172B20]/85 dark:text-[#eef6f0]/85">
                Active production model expanded to{' '}
                <strong>{ACTIVE_MODEL_INFO.totalClasses} classes</strong> (medicinal
                plants, horticultural species, and food crops). Trained with{' '}
                {ACTIVE_MODEL_INFO.framework} in {ACTIVE_MODEL_INFO.trainingEnvironment},
                achieving <strong>{ACTIVE_MODEL_INFO.testAccuracy.toFixed(2)}% test accuracy</strong>,{' '}
                <strong>{ACTIVE_MODEL_INFO.validationAccuracy.toFixed(2)}% validation accuracy</strong>,
                and <strong>{ACTIVE_MODEL_INFO.testLoss.toFixed(4)} test loss</strong>.
              </p>
            </div>

            <div className="grid shrink-0 grid-cols-2 gap-3 sm:grid-cols-2">
              <div className="rounded-2xl border border-[#d4dfd0] bg-white p-4 dark:border-[#1c3a29] dark:bg-[#07140d]">
                <p className="text-xs text-[#64748B] dark:text-[#94a99c]">
                  Test Accuracy
                </p>
                <p className="mt-1 text-2xl font-bold text-[#166534] dark:text-[#4ade80]">
                  {ACTIVE_MODEL_INFO.testAccuracy.toFixed(2)}%
                </p>
              </div>
              <div className="rounded-2xl border border-[#d4dfd0] bg-white p-4 dark:border-[#1c3a29] dark:bg-[#07140d]">
                <p className="text-xs text-[#64748B] dark:text-[#94a99c]">
                  Validation Accuracy
                </p>
                <p className="mt-1 text-2xl font-bold text-[#052E16] dark:text-[#eef6f0]">
                  {ACTIVE_MODEL_INFO.validationAccuracy.toFixed(2)}%
                </p>
              </div>
              <div className="rounded-2xl border border-[#d4dfd0] bg-white p-4 dark:border-[#1c3a29] dark:bg-[#07140d]">
                <p className="text-xs text-[#64748B] dark:text-[#94a99c]">
                  Test Loss
                </p>
                <p className="mt-1 text-lg font-bold text-[#052E16] dark:text-[#eef6f0]">
                  {ACTIVE_MODEL_INFO.testLoss.toFixed(4)}
                </p>
              </div>
              <div className="rounded-2xl border border-[#d4dfd0] bg-white p-4 dark:border-[#1c3a29] dark:bg-[#07140d]">
                <p className="text-xs text-[#64748B] dark:text-[#94a99c]">
                  Supported Classes
                </p>
                <p className="mt-1 text-lg font-bold text-[#052E16] dark:text-[#eef6f0]">
                  {ACTIVE_MODEL_INFO.totalClasses}
                </p>
              </div>
            </div>
          </div>

          <div className="mt-5 flex items-start gap-2.5 rounded-xl border border-[#d4dfd0] bg-white/80 p-3.5 text-xs text-[#64748B] dark:border-[#1c3a29] dark:bg-[#07140d] dark:text-[#94a99c]">
            <Activity className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
            <p>
              <span className="font-semibold text-[#172B20] dark:text-[#eef6f0]">
                Sample Inference Check:{' '}
              </span>
              {SAMPLE_EXPERIMENT.note}
            </p>
          </div>
        </section>
      )}

      {/* Model Comparison Charts */}
      <section className="mt-10 grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Validation Accuracy Comparison (%)
          </h3>
          <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
            Higher is better · Selected Optimized CNN highlighted in green
          </p>
          <div className="mt-4">
            <ModelAccuracyChart />
          </div>
        </div>

        <div className="rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
          <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
            Validation Loss Comparison
          </h3>
          <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
            Lower is better · Categorical cross-entropy validation loss
          </p>
          <div className="mt-4">
            <ModelLossChart />
          </div>
        </div>
      </section>

      {/* Model Comparison Table */}
      <section className="mt-10 rounded-2xl border border-[#e2e8de] bg-white p-6 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
              CNN Experiment Comparison Table
            </h3>
            <p className="mt-0.5 text-xs text-[#64748B] dark:text-[#94a99c]">
              Exact metrics recorded in results/model_comparison.csv
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#166534] dark:text-[#4ade80]">
            <Database className="h-3.5 w-3.5" />
            Verified Project Results
          </span>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-[#e2e8de] text-xs font-semibold text-[#64748B] uppercase dark:border-[#1c3a29] dark:text-[#94a99c]">
                <th className="py-3 pr-4">Model</th>
                <th className="py-3 pr-4">Validation Accuracy</th>
                <th className="py-3 pr-4">Validation Loss</th>
                <th className="py-3 pr-4">Status</th>
                <th className="py-3">Observations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#e2e8de] dark:divide-[#1c3a29]">
              {MODEL_COMPARISON.map((model) => (
                <tr
                  key={model.id}
                  className={
                    model.selected
                      ? 'bg-[#f0fdf4]/80 dark:bg-[#11291c]/60'
                      : undefined
                  }
                >
                  <td className="py-3.5 pr-4 font-semibold text-[#172B20] dark:text-[#eef6f0]">
                    {model.name}
                  </td>
                  <td className="py-3.5 pr-4 font-mono tabular-nums text-[#166534] dark:text-[#4ade80]">
                    {model.validationAccuracy.toFixed(4)}%
                  </td>
                  <td className="py-3.5 pr-4 font-mono tabular-nums text-[#172B20] dark:text-[#eef6f0]">
                    {model.validationLoss.toFixed(4)}
                  </td>
                  <td className="py-3.5 pr-4">
                    {model.selected ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-[#166534] px-2.5 py-0.5 text-xs font-semibold text-white dark:bg-[#16A34A] dark:text-[#052E16]">
                        <CheckCircle2 className="h-3 w-3" />
                        Selected
                      </span>
                    ) : (
                      <span className="rounded-full border border-[#e2e8de] px-2.5 py-0.5 text-xs text-[#64748B] dark:border-[#1c3a29] dark:text-[#94a99c]">
                        Evaluated
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 text-xs text-[#64748B] dark:text-[#94a99c]">
                    {model.notes}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Unavailable Evaluation Artifacts (Honest Reporting) */}
      <section className="mt-10">
        <h2 className="font-sans text-lg font-semibold text-[#172B20] dark:text-[#eef6f0]">
          Detailed Training & Test Evaluation Artifacts
        </h2>
        <p className="mt-1 text-xs text-[#64748B] dark:text-[#94a99c]">
          Only verified metrics stored in the repository are plotted. Missing evaluation
          artifacts are never fabricated.
        </p>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {!ARTIFACT_AVAILABILITY.perClassDistribution && (
            <UnavailableMetricCard
              title="Per-Class Image Distribution & Dimensions"
              detail="Per-class image count CSV and image dimension histogram files were not exported to the results directory."
            />
          )}
          {!ARTIFACT_AVAILABILITY.trainingCurves && (
            <UnavailableMetricCard
              title="Epoch-by-Epoch Training & Validation Curves"
              detail="Per-epoch history logs (training/validation accuracy and loss curves over 50 epochs) were not saved in results/."
            />
          )}
          {!ARTIFACT_AVAILABILITY.confusionMatrix && (
            <UnavailableMetricCard
              title="90×90 Confusion Matrix"
              detail="Confusion matrix data for Model 4 V4 has not been exported to results/."
            />
          )}
          {!ARTIFACT_AVAILABILITY.classificationReport && (
            <UnavailableMetricCard
              title="Classification Report & Full Test-Set Metrics"
              detail="Per-class precision, recall, F1-score, and full test-split accuracy/loss files are not present in results/."
            />
          )}
        </div>
      </section>
    </div>
  )
}
