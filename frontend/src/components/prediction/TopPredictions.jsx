import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatClassLabel } from '../../utils/plantFormatting'

const BAR_COLORS = ['#166534', '#16A34A', '#4ADE80']

export default function TopPredictions({ predictions = [] }) {
  if (!predictions.length) return null

  const chartData = predictions.map((item, idx) => ({
    name: formatClassLabel(item.plant_name),
    rawName: item.plant_name,
    confidence: Number(item.confidence) || 0,
    rank: idx + 1,
  }))

  return (
    <div className="rounded-2xl border border-[#e2e8de] bg-white p-5 dark:border-[#1c3a29] dark:bg-[#0c1f15]">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-sans text-base font-semibold text-[#172B20] dark:text-[#eef6f0]">
          Top 3 Candidate Predictions
        </h3>
        <span className="text-xs text-[#64748B] dark:text-[#94a99c]">
          Softmax probability (%)
        </span>
      </div>

      <div className="mt-4 space-y-2.5">
        {predictions.map((item, index) => (
          <Link
            key={item.plant_name}
            to={`/plants/${encodeURIComponent(item.plant_name)}`}
            className="flex items-center justify-between rounded-xl border border-[#e2e8de] bg-[#f8faf5] px-3.5 py-2.5 transition-colors hover:border-[#16A34A] dark:border-[#1c3a29] dark:bg-[#07140d] dark:hover:border-[#4ade80]"
          >
            <div className="flex items-center gap-3">
              <span
                className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${
                  index === 0
                    ? 'bg-[#166534] text-white dark:bg-[#16A34A] dark:text-[#052E16]'
                    : 'bg-[#e2e8de] text-[#172B20] dark:bg-[#1c3a29] dark:text-[#eef6f0]'
                }`}
              >
                {index + 1}
              </span>
              <div>
                <p className="text-sm font-semibold text-[#172B20] dark:text-[#eef6f0]">
                  {formatClassLabel(item.plant_name)}
                </p>
                <p className="font-mono text-[11px] text-[#64748B] dark:text-[#94a99c]">
                  Class: {item.plant_name}
                </p>
              </div>
            </div>

            <span className="text-sm font-bold tabular-nums text-[#166534] dark:text-[#4ade80]">
              {Number(item.confidence).toFixed(2)}%
            </span>
          </Link>
        ))}
      </div>

      <div className="mt-5 h-44 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.35} />
            <XAxis
              type="number"
              domain={[0, 100]}
              tick={{ fontSize: 11, fill: '#64748B' }}
              unit="%"
            />
            <YAxis
              type="category"
              dataKey="name"
              width={98}
              tick={{ fontSize: 11, fill: '#64748B' }}
            />
            <Tooltip
              formatter={(value) => [`${Number(value).toFixed(2)}%`, 'Confidence']}
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #d4dfd0',
                fontSize: '12px',
              }}
            />
            <Bar dataKey="confidence" radius={[0, 6, 6, 0]} barSize={20}>
              {chartData.map((entry, idx) => (
                <Cell
                  key={entry.rawName}
                  fill={BAR_COLORS[idx % BAR_COLORS.length]}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
