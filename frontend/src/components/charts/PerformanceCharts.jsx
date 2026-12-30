import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { DATASET_STATS, MODEL_COMPARISON } from '../../utils/mlMetrics'

export function ModelAccuracyChart() {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={MODEL_COMPARISON}
          margin={{ top: 12, right: 16, left: 0, bottom: 16 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
          <XAxis
            dataKey="shortName"
            tick={{ fontSize: 12, fill: '#64748B' }}
            interval={0}
          />
          <YAxis
            domain={[0, 100]}
            unit="%"
            tick={{ fontSize: 12, fill: '#64748B' }}
          />
          <Tooltip
            formatter={(value) => [`${Number(value).toFixed(2)}%`, 'Validation Accuracy']}
            contentStyle={{
              borderRadius: '12px',
              border: '1px solid #d4dfd0',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="validationAccuracy" radius={[8, 8, 0, 0]} barSize={44}>
            {MODEL_COMPARISON.map((entry) => (
              <Cell
                key={entry.id}
                fill={entry.selected ? '#16A34A' : '#94a3b8'}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function ModelLossChart() {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={MODEL_COMPARISON}
          margin={{ top: 12, right: 16, left: 0, bottom: 16 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
          <XAxis
            dataKey="shortName"
            tick={{ fontSize: 12, fill: '#64748B' }}
            interval={0}
          />
          <YAxis tick={{ fontSize: 12, fill: '#64748B' }} />
          <Tooltip
            formatter={(value) => [Number(value).toFixed(4), 'Validation Loss']}
            contentStyle={{
              borderRadius: '12px',
              border: '1px solid #d4dfd0',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="validationLoss" radius={[8, 8, 0, 0]} barSize={44}>
            {MODEL_COMPARISON.map((entry) => (
              <Cell
                key={entry.id}
                fill={entry.selected ? '#166534' : '#cbd5e1'}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function OrientationDonutChart() {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={DATASET_STATS.orientation}
            dataKey="count"
            nameKey="name"
            cx="50%"
            cy="50%"
            innerRadius={58}
            outerRadius={86}
            paddingAngle={3}
          >
            {DATASET_STATS.orientation.map((entry) => (
              <Cell key={entry.name} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            formatter={(value, name) => [`${Number(value).toLocaleString()} images`, name]}
            contentStyle={{
              borderRadius: '12px',
              border: '1px solid #d4dfd0',
              fontSize: '12px',
            }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

export function DatasetSplitChart() {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={DATASET_STATS.splits}
          margin={{ top: 12, right: 16, left: 0, bottom: 8 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
          <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748B' }} />
          <YAxis tick={{ fontSize: 12, fill: '#64748B' }} />
          <Tooltip
            formatter={(value) => [`${Number(value).toLocaleString()} images`, 'Count']}
            contentStyle={{
              borderRadius: '12px',
              border: '1px solid #d4dfd0',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="count" radius={[8, 8, 0, 0]} barSize={48}>
            {DATASET_STATS.splits.map((entry) => (
              <Cell key={entry.name} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
