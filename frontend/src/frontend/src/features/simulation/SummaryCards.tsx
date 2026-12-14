import type { SimulationResponse } from '../../api/types'
import { formatCurrency, formatNumber, formatPercent, formatYears } from '../../lib/format'

interface SummaryCardsProps {
  result: SimulationResponse
}

interface Card {
  label: string
  value: string
  detail?: string
}

/** Indicadores principais do resultado, no espírito do Quadro 4 do TCC. */
export function SummaryCards({ result }: SummaryCardsProps) {
  const { array, inverter, generation, financial, module } = result
  const cfg = inverter.configuration
  const cards: Card[] = [
    {
      label: 'Potência de pico requerida',
      value: `${formatNumber(array.peak_power_kwp)} kWp`,
      detail: `Consumo faturável: ${formatNumber(result.consumption.billable_consumption_kwh, 1)} kWh/mês`,
    },
    {
      label: 'Módulos',
      value: `${array.module_count} × ${formatNumber(module.power_wp, 0)} Wp`,
      detail: array.area_limited
        ? `Limitado pela área (necessários: ${array.required_modules})`
        : `${module.manufacturer} ${module.model}`,
    },
    {
      label: 'Potência instalada',
      value: `${formatNumber(array.installed_power_kwp)} kWp`,
      detail: `Compensa ${formatPercent(Math.min(array.coverage_ratio, 1), 0)} do consumo faturável`,
    },
    {
      label: 'Área ocupada',
      value: `${formatNumber(array.occupied_area_m2, 1)} m²`,
      detail: `Disponível: ${formatNumber(array.available_area_m2, 1)} m²`,
    },
    {
      label: 'Inversor',
      value: `${formatNumber(inverter.inverter.nominal_ac_power_w / 1000, 1)} kW`,
      detail: `${inverter.inverter.manufacturer} ${inverter.inverter.model} · ${cfg.modules_in_series} em série × ${cfg.parallel_strings} string(s) · FDI ${formatNumber(inverter.dc_ac_ratio)}`,
    },
    {
      label: 'Geração no 1º ano',
      value: `${formatNumber(generation.first_year_kwh, 0)} kWh`,
      detail: `Ano ${generation.yearly_kwh.length}: ${formatNumber(generation.yearly_kwh.at(-1), 0)} kWh`,
    },
    {
      label: 'Investimento estimado',
      value: formatCurrency(financial.investment_brl),
      detail: `${formatCurrency(financial.cost_per_kwp_brl)} por kWp`,
    },
    {
      label: 'Economia anual (1º ano)',
      value: formatCurrency(financial.first_year_gross_savings_brl),
      detail: financial.apply_fio_b
        ? `Líquida do Fio B: ${formatCurrency(financial.first_year_net_savings_brl)}`
        : 'Bruta (Fio B não aplicado)',
    },
    {
      label: 'Tempo de retorno (Eq. 5)',
      value: formatYears(financial.simple_payback_years),
      detail:
        financial.net_payback_years !== null
          ? `Fluxo líquido acumulado: ${formatYears(financial.net_payback_years)}`
          : 'Não recuperado no horizonte',
    },
    {
      label: 'VPL / TIR',
      value: formatCurrency(financial.npv_brl),
      detail: `TIR ${formatPercent(financial.irr)} · taxa ${formatPercent(financial.discount_rate, 0)} a.a.`,
    },
  ]

  return (
    <div className="cards">
      {cards.map((card) => (
        <div className="card" key={card.label}>
          <span className="card__label">{card.label}</span>
          <strong className="card__value">{card.value}</strong>
          {card.detail ? <span className="card__detail">{card.detail}</span> : null}
        </div>
      ))}
    </div>
  )
}
