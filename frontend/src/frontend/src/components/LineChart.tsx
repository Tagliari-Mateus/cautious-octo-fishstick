/** Gráfico de linha em SVG puro para séries anuais (ex.: fluxo de caixa acumulado). */
interface LineChartProps {
  title: string
  xValues: readonly number[]
  yValues: readonly number[]
  formatX?: (value: number) => string
  formatY?: (value: number) => string
  marker?: { x: number; label: string }
  unit?: string
}

const WIDTH = 720
const HEIGHT = 260
const MARGIN = { top: 24, right: 20, bottom: 36, left: 76 }

export function LineChart({
  title,
  xValues,
  yValues,
  formatX = String,
  formatY = String,
  marker,
  unit,
}: LineChartProps) {
  const innerWidth = WIDTH - MARGIN.left - MARGIN.right
  const innerHeight = HEIGHT - MARGIN.top - MARGIN.bottom
  const minX = Math.min(...xValues)
  const maxX = Math.max(...xValues)
  const minY = Math.min(0, ...yValues)
  const maxY = Math.max(0, ...yValues)
  const spanY = maxY - minY || 1
  const scaleX = (x: number) => MARGIN.left + ((x - minX) / (maxX - minX || 1)) * innerWidth
  const scaleY = (y: number) => MARGIN.top + innerHeight - ((y - minY) / spanY) * innerHeight
  const path = xValues
    .map(
      (x, index) =>
        `${index === 0 ? 'M' : 'L'}${scaleX(x).toFixed(1)},${scaleY(yValues[index] ?? 0).toFixed(1)}`,
    )
    .join(' ')
  const ticksY = [minY, minY + spanY * 0.25, minY + spanY * 0.5, minY + spanY * 0.75, maxY]

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={title}>
        <title>{title}</title>
        {ticksY.map((tick) => (
          <g key={tick}>
            <line
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={scaleY(tick)}
              y2={scaleY(tick)}
              className="chart__grid"
            />
            <text x={MARGIN.left - 8} y={scaleY(tick) + 4} textAnchor="end" className="chart__axis">
              {formatY(tick)}
            </text>
          </g>
        ))}
        <line
          x1={MARGIN.left}
          x2={WIDTH - MARGIN.right}
          y1={scaleY(0)}
          y2={scaleY(0)}
          className="chart__zero"
        />
        <path d={path} className="chart__line" />
        {xValues.map((x, index) => (
          <circle
            key={x}
            cx={scaleX(x)}
            cy={scaleY(yValues[index] ?? 0)}
            r={3}
            className="chart__point"
          >
            <title>{`${formatX(x)}: ${formatY(yValues[index] ?? 0)}${unit ? ` ${unit}` : ''}`}</title>
          </circle>
        ))}
        {xValues
          .filter(
            (_, index) =>
              index % Math.ceil(xValues.length / 12) === 0 || index === xValues.length - 1,
          )
          .map((x) => (
            <text
              key={`label-${x}`}
              x={scaleX(x)}
              y={HEIGHT - MARGIN.bottom + 18}
              textAnchor="middle"
              className="chart__axis"
            >
              {formatX(x)}
            </text>
          ))}
        {marker ? (
          <g>
            <line
              x1={scaleX(marker.x)}
              x2={scaleX(marker.x)}
              y1={MARGIN.top}
              y2={MARGIN.top + innerHeight}
              className="chart__reference"
            />
            <text x={scaleX(marker.x) + 6} y={MARGIN.top + 12} className="chart__reference-label">
              {marker.label}
            </text>
          </g>
        ) : null}
      </svg>
      {unit ? <figcaption className="chart__caption">Valores em {unit}</figcaption> : null}
    </figure>
  )
}
