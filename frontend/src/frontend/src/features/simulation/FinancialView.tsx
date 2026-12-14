import type { FinancialResult } from '../../api/types'
import { LineChart } from '../../components/LineChart'
import { formatCurrency, formatNumber, formatPercent, formatYears } from '../../lib/format'

interface FinancialViewProps {
  financial: FinancialResult
}

/** Indicadores de retorno (RF10), fluxo de caixa acumulado e tabela ano a ano. */
export function FinancialView({ financial }: FinancialViewProps) {
  const years = financial.cash_flows.map((flow) => flow.year_index)
  const cumulative = financial.cash_flows.map((flow) => flow.cumulative_net_brl)

  return (
    <div className="stack">
      <dl className="specs specs--grid">
        <div>
          <dt>Investimento</dt>
          <dd>{formatCurrency(financial.investment_brl)}</dd>
        </div>
        <div>
          <dt>Economia bruta (1º ano)</dt>
          <dd>{formatCurrency(financial.first_year_gross_savings_brl)}</dd>
        </div>
        <div>
          <dt>Economia líquida (1º ano)</dt>
          <dd>{formatCurrency(financial.first_year_net_savings_brl)}</dd>
        </div>
        <div>
          <dt>Retorno simples (Eq. 5)</dt>
          <dd>{formatYears(financial.simple_payback_years)}</dd>
        </div>
        <div>
          <dt>Retorno pelo fluxo líquido</dt>
          <dd>
            {financial.net_payback_years === null ? '—' : formatYears(financial.net_payback_years)}
          </dd>
        </div>
        <div>
          <dt>VPL ({formatPercent(financial.discount_rate, 0)} a.a.)</dt>
          <dd>{formatCurrency(financial.npv_brl)}</dd>
        </div>
        <div>
          <dt>TIR</dt>
          <dd>{formatPercent(financial.irr)}</dd>
        </div>
        <div>
          <dt>Fio B (Lei 14.300/2022)</dt>
          <dd>{financial.apply_fio_b ? 'Aplicado' : 'Não aplicado'}</dd>
        </div>
      </dl>

      <LineChart
        title="Fluxo de caixa líquido acumulado ao longo do horizonte de análise"
        xValues={years}
        yValues={cumulative}
        formatX={(year) => `Ano ${year}`}
        formatY={(value) => formatNumber(value / 1000, 1) + ' mil'}
        marker={
          financial.net_payback_years !== null
            ? {
                x: financial.net_payback_years,
                label: `Retorno: ${formatYears(financial.net_payback_years)}`,
              }
            : undefined
        }
        unit="R$"
      />

      <div className="table-wrap">
        <table className="table table--compact">
          <caption>Fluxo de caixa anual</caption>
          <thead>
            <tr>
              <th scope="col" className="num">
                Ano
              </th>
              <th scope="col" className="num">
                Civil
              </th>
              <th scope="col" className="num">
                Geração (kWh)
              </th>
              <th scope="col" className="num">
                Compensada (kWh)
              </th>
              <th scope="col" className="num">
                Economia bruta
              </th>
              <th scope="col" className="num">
                Fio B
              </th>
              <th scope="col" className="num">
                Economia líquida
              </th>
              <th scope="col" className="num">
                Acumulado
              </th>
            </tr>
          </thead>
          <tbody>
            {financial.cash_flows.map((flow) => (
              <tr key={flow.year_index}>
                <td className="num">{flow.year_index}</td>
                <td className="num">{flow.calendar_year}</td>
                <td className="num">{formatNumber(flow.generation_kwh, 0)}</td>
                <td className="num">{formatNumber(flow.compensated_kwh, 0)}</td>
                <td className="num">{formatCurrency(flow.gross_savings_brl)}</td>
                <td className="num">
                  {formatCurrency(flow.fio_b_charge_brl)}{' '}
                  <small className="muted">({formatPercent(flow.fio_b_share, 0)})</small>
                </td>
                <td className="num">{formatCurrency(flow.net_savings_brl)}</td>
                <td className={`num ${flow.cumulative_net_brl >= 0 ? 'positive' : 'negative'}`}>
                  {formatCurrency(flow.cumulative_net_brl)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
