import type { SimulationResponse } from '../../api/types'
import { BarChart } from '../../components/BarChart'
import { formatNumber, MONTHS_SHORT } from '../../lib/format'

interface GenerationViewProps {
  result: SimulationResponse
}

const YEAR_MARKS = new Set([1, 5, 10, 15, 20, 25])

/** Geração mensal estimada versus consumo médio (Figura 4 do TCC) e série anual com degradação. */
export function GenerationView({ result }: GenerationViewProps) {
  const { generation, consumption } = result
  const monthly = generation.monthly_first_year_kwh
  const deficitMonths = monthly.filter(
    (value) => value < consumption.billable_consumption_kwh,
  ).length

  return (
    <div className="stack">
      <BarChart
        title="Geração mensal estimada no primeiro ano versus consumo médio"
        categories={MONTHS_SHORT}
        values={monthly}
        formatValue={(value) => formatNumber(value, 0)}
        referenceLine={{
          value: consumption.average_consumption_kwh,
          label: `Consumo médio mensal: ${formatNumber(consumption.average_consumption_kwh, 0)} kWh`,
        }}
        unit="kWh"
      />
      <p className="muted">
        Em {deficitMonths} mês(es) a geração fica abaixo do consumo faturável (
        {formatNumber(consumption.billable_consumption_kwh, 0)} kWh); o déficit é compensado pelos
        créditos dos meses de maior irradiância, o que justifica o uso da média anual no
        dimensionamento.
      </p>
      <div className="table-wrap">
        <table className="table table--compact">
          <caption>
            Geração anual com degradação de {formatNumber(generation.degradation_rate * 100, 2)}%
            a.a.
          </caption>
          <thead>
            <tr>
              <th scope="col">Ano</th>
              {generation.yearly_kwh.map((_, index) =>
                YEAR_MARKS.has(index + 1) || index === generation.yearly_kwh.length - 1 ? (
                  <th scope="col" className="num" key={index}>
                    {index + 1}
                  </th>
                ) : null,
              )}
              <th scope="col" className="num">
                Total
              </th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">kWh</th>
              {generation.yearly_kwh.map((value, index) =>
                YEAR_MARKS.has(index + 1) || index === generation.yearly_kwh.length - 1 ? (
                  <td className="num" key={index}>
                    {formatNumber(value, 0)}
                  </td>
                ) : null,
              )}
              <td className="num">{formatNumber(generation.lifetime_kwh, 0)}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}
