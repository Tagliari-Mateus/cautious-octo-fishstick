import { useState, useTransition } from 'react'

import { api, describeError } from '../../api/client'
import type { CompleteSimulationRequest, SimulationResponse } from '../../api/types'
import { Alert } from '../../components/Alert'
import { formatCurrency, formatNumber, formatYears } from '../../lib/format'

interface SensitivityPanelProps {
  request: CompleteSimulationRequest
}

interface SensitivityRow {
  performanceRatio: number
  result: SimulationResponse
}

const PERFORMANCE_RATIOS = [0.7, 0.74, 0.78, 0.8]

/**
 * Sensibilidade à taxa de desempenho (Tabela 1 do TCC): repete a simulação para
 * TD entre 0,70 e 0,80 mantendo as demais entradas, evidenciando o efeito da premissa.
 */
export function SensitivityPanel({ request }: SensitivityPanelProps) {
  const [rows, setRows] = useState<SensitivityRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isPending, startTransition] = useTransition()

  const current = request.premises.performance_ratio
  const ratios = [...new Set([...PERFORMANCE_RATIOS, current])].sort((a, b) => a - b)

  function run() {
    startTransition(async () => {
      setError(null)
      try {
        const results = await Promise.all(
          ratios.map((ratio) =>
            api.simulate({
              ...request,
              premises: { ...request.premises, performance_ratio: ratio },
            }),
          ),
        )
        startTransition(() =>
          setRows(
            results.map((result, index) => ({ performanceRatio: ratios[index] ?? 0, result })),
          ),
        )
      } catch (caught) {
        startTransition(() => setError(describeError(caught)))
      }
    })
  }

  return (
    <div className="stack">
      <p>
        A taxa de desempenho está no denominador da Equação 2 e é a premissa de maior influência no
        resultado. Compare o dimensionamento para diferentes valores de TD, mantendo as demais
        entradas.
      </p>
      <div>
        <button type="button" className="button" onClick={run} disabled={isPending}>
          {isPending ? 'Calculando…' : rows ? 'Recalcular' : 'Calcular sensibilidade'}
        </button>
      </div>
      {error ? <Alert kind="error">{error}</Alert> : null}
      {rows ? (
        <div className="table-wrap">
          <table className="table table--compact">
            <caption>Sensibilidade do dimensionamento à taxa de desempenho</caption>
            <thead>
              <tr>
                <th scope="col" className="num">
                  TD
                </th>
                <th scope="col" className="num">
                  Potência de pico (kWp)
                </th>
                <th scope="col" className="num">
                  Módulos
                </th>
                <th scope="col" className="num">
                  Potência instalada (kWp)
                </th>
                <th scope="col" className="num">
                  Investimento
                </th>
                <th scope="col" className="num">
                  Retorno (Eq. 5)
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ performanceRatio, result }) => (
                <tr
                  key={performanceRatio}
                  className={performanceRatio === current ? 'row--ok' : undefined}
                >
                  <td className="num">{formatNumber(performanceRatio, 2)}</td>
                  <td className="num">{formatNumber(result.array.peak_power_kwp)}</td>
                  <td className="num">{result.array.module_count}</td>
                  <td className="num">{formatNumber(result.array.installed_power_kwp)}</td>
                  <td className="num">{formatCurrency(result.financial.investment_brl)}</td>
                  <td className="num">{formatYears(result.financial.simple_payback_years)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
