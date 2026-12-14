import { Field } from '../../components/Field'
import { formatNumber, parseDecimal } from '../../lib/format'
import { MONTH_COUNT } from './formState'

interface ConsumptionInputsProps {
  values: string[]
  availabilityCostKwh: number | undefined
  error?: string
  onChange: (values: string[]) => void
}

/** Doze campos de consumo mensal com atalhos de preenchimento e resumo ao vivo. */
export function ConsumptionInputs({
  values,
  availabilityCostKwh,
  error,
  onChange,
}: ConsumptionInputsProps) {
  const parsed = values.map(parseDecimal).filter((value): value is number => value !== null)
  const average = parsed.length
    ? parsed.reduce((sum, value) => sum + value, 0) / parsed.length
    : null
  const atMinimum =
    availabilityCostKwh === undefined
      ? 0
      : parsed.filter((value) => value <= availabilityCostKwh).length

  function setValue(index: number, value: string) {
    onChange(values.map((current, i) => (i === index ? value : current)))
  }

  function repeatFirst() {
    const first = values[0] ?? ''
    onChange(values.map(() => first))
  }

  return (
    <fieldset className="fieldset">
      <legend>Consumo mensal (kWh)</legend>
      <p className="fieldset__help">
        Copie os valores das últimas faturas. Meses faturados pelo custo de disponibilidade
        {availabilityCostKwh !== undefined ? ` (${availabilityCostKwh} kWh)` : ''} são identificados
        e excluídos da média automaticamente.
      </p>
      <div className="consumption-grid" role="group" aria-label="Consumo mensal em kWh">
        {Array.from({ length: MONTH_COUNT }, (_, index) => (
          <Field key={index} id={`consumption-${index}`} label={`Mês ${index + 1}`}>
            <input
              id={`consumption-${index}`}
              type="number"
              inputMode="decimal"
              min={0}
              step="any"
              placeholder="kWh"
              value={values[index] ?? ''}
              aria-invalid={error ? true : undefined}
              onChange={(event) => setValue(index, event.target.value)}
            />
          </Field>
        ))}
      </div>
      <div className="fieldset__actions">
        <button type="button" className="button button--ghost" onClick={repeatFirst}>
          Repetir o 1º valor em todos
        </button>
        <button
          type="button"
          className="button button--ghost"
          onClick={() => onChange(values.map(() => ''))}
        >
          Limpar
        </button>
        <span className="fieldset__summary" aria-live="polite">
          {parsed.length ? (
            <>
              {parsed.length} mês(es) · média {formatNumber(average, 1)} kWh
              {atMinimum ? ` · ${atMinimum} pelo mínimo` : ''}
            </>
          ) : (
            'Nenhum mês informado'
          )}
        </span>
      </div>
      {error ? (
        <small className="field__error" role="alert">
          {error}
        </small>
      ) : null}
    </fieldset>
  )
}
