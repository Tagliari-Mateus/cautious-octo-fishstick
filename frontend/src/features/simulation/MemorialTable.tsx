import type { CalculationStep } from '../../api/types'
import { formatNumber } from '../../lib/format'

interface MemorialTableProps {
  steps: CalculationStep[]
}

function formatResult(step: CalculationStep): string {
  if (step.unit.startsWith('R$')) return `R$ ${formatNumber(step.result)}${step.unit.slice(2)}`
  if (step.unit === 'módulos') return `${formatNumber(step.result, 0)} módulos`
  return `${formatNumber(step.result)}${step.unit ? ` ${step.unit}` : ''}`
}

/** Memorial de cálculo: equação, substituição numérica e resultado de cada etapa (RNF06). */
export function MemorialTable({ steps }: MemorialTableProps) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">Etapa</th>
            <th scope="col">Equação</th>
            <th scope="col">Substituição</th>
            <th scope="col" className="num">
              Resultado
            </th>
          </tr>
        </thead>
        <tbody>
          {steps.map((step) => (
            <tr key={step.code}>
              <td>
                {step.description}
                {step.reference ? <small className="muted">{step.reference}</small> : null}
              </td>
              <td className="mono">{step.equation}</td>
              <td className="mono">{step.substitution}</td>
              <td className="num">{formatResult(step)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
