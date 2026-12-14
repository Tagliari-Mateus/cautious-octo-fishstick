import type { IrradianceResult } from '../../api/types'
import { Alert } from '../../components/Alert'
import { BarChart } from '../../components/BarChart'
import { formatNumber, MONTHS_SHORT } from '../../lib/format'

interface IrradianceViewProps {
  irradiance: IrradianceResult
}

/** Horas de sol pleno mensais com a fonte sempre informada (RF05). */
export function IrradianceView({ irradiance }: IrradianceViewProps) {
  return (
    <div className="stack">
      <p>
        <strong>Fonte:</strong> {irradiance.source_description}
        {irradiance.from_cache ? ' (valor em cache local)' : ''} · coordenadas{' '}
        {formatNumber(irradiance.latitude, 4)}, {formatNumber(irradiance.longitude, 4)}
      </p>
      {irradiance.is_approximate ? (
        <Alert kind="warning" title="Valores aproximados">
          A base externa estava indisponível; foram usados valores da base local de contingência.
          Repita a simulação mais tarde para obter dados precisos.
        </Alert>
      ) : null}
      <BarChart
        title="Horas de sol pleno mensais (kWh/m²·dia)"
        categories={MONTHS_SHORT}
        values={irradiance.monthly_hsp}
        formatValue={(value) => formatNumber(value, 2)}
        referenceLine={{
          value: irradiance.annual_hsp,
          label: `Média anual: ${formatNumber(irradiance.annual_hsp, 2)}`,
        }}
        unit="kWh/m²·dia"
      />
    </div>
  )
}
