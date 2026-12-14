/**
 * Gráfico de barras em SVG puro, responsivo pelo `viewBox`.
 * Cores vêm de variáveis CSS para acompanhar o tema claro/escuro.
 */
interface BarChartProps {
  title: string
  categories: readonly string[]
  values: readonly number[]
  formatValue?: (value: number) => string
  referenceLine?: { value: number; label: string }
  unit?: string
}

const WIDTH = 720
const HEIGHT = 280
const MARGIN = { top: 28, right: 16, bottom: 36, left: 52 }

function niceMax(value: number): number {
  if (value <= 0) return 1
  const magnitude = 10 ** Math.floor(Math.log10(value))
  const normalized = value / magnitude
  const step = normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10
  return step * magnitude
}

export function BarChart({
  title,
  categories,
  values,
  formatValue = (v) => String(Math.round(v)),
  referenceLine,
  unit,
}: BarChartProps) {
  const innerWidth = WIDTH - MARGIN.left - MARGIN.right
  const innerHeight = HEIGHT - MARGIN.top - MARGIN.bottom
  const maxValue = niceMax(Math.max(...values, referenceLine?.value ?? 0) * 1.1)
  const scaleY = (value: number) => MARGIN.top + innerHeight - (value / maxValue) * innerHeight
  const slot = innerWidth / Math.max(values.length, 1)
  const barWidth = slot * 0.62
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((fraction) => fraction * maxValue)

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={title}>
        <title>{title}</title>
        {ticks.map((tick) => (
          <g key={tick}>
            <line
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={scaleY(tick)}
              y2={scaleY(tick)}
              className="chart__grid"
            />
            <text x={MARGIN.left - 8} y={scaleY(tick) + 4} textAnchor="end" className="chart__axis">
              {formatValue(tick)}
            </text>
          </g>
        ))}
        {values.map((value, index) => {
          const x = MARGIN.left + index * slot + (slot - barWidth) / 2
          const y = scaleY(value)
          return (
            <g key={categories[index] ?? index}>
              <rect
                x={x}
                y={y}
                width={barWidth}
                height={MARGIN.top + innerHeight - y}
                rx={3}
                className="chart__bar"
              >
                <title>{`${categories[index]}: ${formatValue(value)}${unit ? ` ${unit}` : ''}`}</title>
              </rect>
              <text x={x + barWidth / 2} y={y - 6} textAnchor="middle" className="chart__value">
                {formatValue(value)}
              </text>
              <text
                x={x + barWidth / 2}
                y={HEIGHT - MARGIN.bottom + 18}
                textAnchor="middle"
                className="chart__axis"
              >
                {categories[index]}
              </text>
            </g>
          )
        })}
        {referenceLine ? (
          <g>
            <line
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={scaleY(referenceLine.value)}
              y2={scaleY(referenceLine.value)}
              className="chart__reference"
            />
            {/* Legenda no topo, fora da área das barras */}
            <line
              x1={MARGIN.left}
              x2={MARGIN.left + 28}
              y1={12}
              y2={12}
              className="chart__reference"
            />
            <text x={MARGIN.left + 34} y={16} textAnchor="start" className="chart__reference-label">
              {referenceLine.label}
            </text>
          </g>
        ) : null}
      </svg>
      {unit ? <figcaption className="chart__caption">Valores em {unit}</figcaption> : null}
    </figure>
  )
}
