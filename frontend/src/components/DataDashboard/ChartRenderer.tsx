import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'

interface ChartDef {
  type: 'bar' | 'line' | 'pie'
  title: string
  data: { name: string; value: number }[]
  color?: string
  xLabel?: string
  yLabel?: string
}

interface ChartConfig {
  charts: ChartDef[]
}

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316']

interface Props {
  config: string
}

export default function ChartRenderer({ config }: Props) {
  let parsed: ChartConfig | null = null

  try {
    parsed = JSON.parse(config)
  } catch {
    return (
      <div className="my-3 p-3 bg-red-900/20 border border-red-800 rounded-lg text-red-400 text-xs">
        Invalid chart configuration
      </div>
    )
  }

  if (!parsed?.charts?.length) return null

  return (
    <div className="my-4 grid grid-cols-1 gap-4">
      {parsed.charts.map((chart, i) => (
        <div key={i} className="bg-gray-900 border border-gray-700 rounded-xl p-4">
          <h4 className="text-sm font-semibold text-white mb-4">{chart.title}</h4>
          {chart.type === 'bar' && <BarChartView chart={chart} />}
          {chart.type === 'line' && <LineChartView chart={chart} />}
          {chart.type === 'pie' && <PieChartView chart={chart} index={i} />}
        </div>
      ))}
    </div>
  )
}

function BarChartView({ chart }: { chart: ChartDef }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={chart.data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f9fafb' }}
          cursor={{ fill: 'rgba(255,255,255,0.05)' }}
        />
        <Bar dataKey="value" fill={chart.color ?? '#3b82f6'} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

function LineChartView({ chart }: { chart: ChartDef }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <LineChart data={chart.data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f9fafb' }}
        />
        <Line
          type="monotone"
          dataKey="value"
          stroke={chart.color ?? '#10b981'}
          strokeWidth={2}
          dot={{ fill: chart.color ?? '#10b981', r: 4 }}
          activeDot={{ r: 6 }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}

function PieChartView({ chart, index }: { chart: ChartDef; index: number }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie
          data={chart.data}
          cx="50%"
          cy="50%"
          outerRadius={90}
          dataKey="value"
          label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
          labelLine={{ stroke: '#6b7280' }}
        >
          {chart.data.map((_, i) => (
            <Cell key={i} fill={COLORS[(index + i) % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f9fafb' }}
        />
        <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  )
}
