import { Field } from '../../components/Field'
import type { FormErrors, PremisesForm } from './formState'

interface PremisesFieldsProps {
  premises: PremisesForm
  errors: FormErrors
  onChange: (next: PremisesForm) => void
}

/** Premissas ajustáveis do cálculo; todas são ecoadas no memorial. */
export function PremisesFields({ premises, errors, onChange }: PremisesFieldsProps) {
  function set<K extends keyof PremisesForm>(key: K, value: PremisesForm[K]) {
    onChange({ ...premises, [key]: value })
  }

  return (
    <details className="premises">
      <summary>Premissas do cálculo (ajustáveis)</summary>
      <p className="fieldset__help">
        Os valores padrão reproduzem o estudo de caso do TCC. Todas as premissas aparecem no
        memorial de cálculo e no PDF.
      </p>
      <div className="field-grid">
        <Field
          id="performance-ratio"
          label="Taxa de desempenho (TD)"
          hint="Faixa típica em sistemas conectados à rede: 0,70 a 0,80"
          error={errors.performanceRatio}
        >
          <input
            id="performance-ratio"
            type="number"
            inputMode="decimal"
            step={0.01}
            min={0.5}
            max={1}
            value={premises.performanceRatio}
            onChange={(event) => set('performanceRatio', event.target.value)}
          />
        </Field>
        <Field id="cost-per-kwp" label="Custo por kWp instalado (R$)" error={errors.costPerKwp}>
          <input
            id="cost-per-kwp"
            type="number"
            inputMode="decimal"
            step={50}
            min={0}
            value={premises.costPerKwp}
            onChange={(event) => set('costPerKwp', event.target.value)}
          />
        </Field>
        <Field
          id="discount-rate"
          label="Taxa de desconto (% a.a.)"
          hint="Taxa mínima de atratividade para o VPL"
          error={errors.discountRatePct}
        >
          <input
            id="discount-rate"
            type="number"
            inputMode="decimal"
            step={0.5}
            min={0}
            max={100}
            value={premises.discountRatePct}
            onChange={(event) => set('discountRatePct', event.target.value)}
          />
        </Field>
        <Field
          id="degradation-rate"
          label="Degradação dos módulos (% a.a.)"
          hint="Mediana da literatura: 0,5% (Jordan e Kurtz, 2013)"
          error={errors.degradationRatePct}
        >
          <input
            id="degradation-rate"
            type="number"
            inputMode="decimal"
            step={0.1}
            min={0}
            max={99}
            value={premises.degradationRatePct}
            onChange={(event) => set('degradationRatePct', event.target.value)}
          />
        </Field>
        <Field id="analysis-years" label="Horizonte de análise (anos)" error={errors.analysisYears}>
          <input
            id="analysis-years"
            type="number"
            inputMode="numeric"
            step={1}
            min={1}
            max={40}
            value={premises.analysisYears}
            onChange={(event) => set('analysisYears', event.target.value)}
          />
        </Field>
        <Field
          id="installation-year"
          label="Ano de instalação"
          hint="Define o percentual do Fio B (Lei 14.300/2022)"
          error={errors.installationYear}
        >
          <input
            id="installation-year"
            type="number"
            inputMode="numeric"
            step={1}
            min={2000}
            max={2100}
            value={premises.installationYear}
            onChange={(event) => set('installationYear', event.target.value)}
          />
        </Field>
        <Field
          id="min-temp"
          label="Temperatura ambiente mínima (°C)"
          hint="Usada na tensão de circuito aberto a frio"
          error={errors.temperatures}
        >
          <input
            id="min-temp"
            type="number"
            inputMode="decimal"
            step={1}
            min={-30}
            max={30}
            value={premises.minAmbientTemp}
            onChange={(event) => set('minAmbientTemp', event.target.value)}
          />
        </Field>
        <Field
          id="max-temp"
          label="Temperatura ambiente máxima (°C)"
          hint="Usada na tensão de operação a quente"
        >
          <input
            id="max-temp"
            type="number"
            inputMode="decimal"
            step={1}
            min={10}
            max={60}
            value={premises.maxAmbientTemp}
            onChange={(event) => set('maxAmbientTemp', event.target.value)}
          />
        </Field>
        <Field
          id="min-ratio"
          label="Fator de sobredimensionamento mínimo"
          hint="Razão Pcc/Pca aceita para o inversor"
          error={errors.dcAcRatio}
        >
          <input
            id="min-ratio"
            type="number"
            inputMode="decimal"
            step={0.05}
            min={0.1}
            max={2}
            value={premises.minDcAcRatio}
            onChange={(event) => set('minDcAcRatio', event.target.value)}
          />
        </Field>
        <Field id="max-ratio" label="Fator de sobredimensionamento máximo">
          <input
            id="max-ratio"
            type="number"
            inputMode="decimal"
            step={0.05}
            min={0.1}
            max={2}
            value={premises.maxDcAcRatio}
            onChange={(event) => set('maxDcAcRatio', event.target.value)}
          />
        </Field>
      </div>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={premises.applyFioB}
          onChange={(event) => set('applyFioB', event.target.checked)}
        />
        Aplicar a cobrança progressiva da parcela Fio B (Lei nº 14.300/2022)
      </label>
    </details>
  )
}
