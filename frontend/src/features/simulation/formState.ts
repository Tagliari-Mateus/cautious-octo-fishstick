/**
 * Estado do formulário de simulação, validação e conversão para `SimulationRequest`.
 *
 * Os campos numéricos são mantidos como texto enquanto o usuário digita e só
 * são convertidos no envio, o que evita "brigar" com o cursor do usuário.
 */
import type { CompleteSimulationRequest, ConnectionType } from '../../api/types'
import { parseDecimal } from '../../lib/format'

export interface PremisesForm {
  installationYear: string
  performanceRatio: string
  degradationRatePct: string
  analysisYears: string
  costPerKwp: string
  discountRatePct: string
  applyFioB: boolean
  minAmbientTemp: string
  maxAmbientTemp: string
  minDcAcRatio: string
  maxDcAcRatio: string
}

export type TariffMode = 'catalog' | 'manual'

export interface SimulationForm {
  /** Doze campos de consumo (kWh); vazios são ignorados. */
  consumption: string[]
  connectionType: ConnectionType
  latitude: string
  longitude: string
  availableArea: string
  moduleId: string
  tariffMode: TariffMode
  tariffId: string
  energyTariff: string
  tusdFioB: string
  premises: PremisesForm
}

export type FormErrors = Partial<Record<string, string>>

export const MONTH_COUNT = 12

export function defaultPremises(): PremisesForm {
  return {
    installationYear: String(new Date().getFullYear()),
    performanceRatio: '0.78',
    degradationRatePct: '0.5',
    analysisYears: '25',
    costPerKwp: '4600',
    discountRatePct: '10',
    applyFioB: true,
    minAmbientTemp: '0',
    maxAmbientTemp: '40',
    minDcAcRatio: '0.8',
    maxDcAcRatio: '1.35',
  }
}

export function createEmptyForm(): SimulationForm {
  return {
    consumption: Array.from({ length: MONTH_COUNT }, () => ''),
    connectionType: 'single_phase',
    latitude: '',
    longitude: '',
    availableArea: '',
    moduleId: '',
    tariffMode: 'catalog',
    tariffId: '',
    energyTariff: '',
    tusdFioB: '',
    premises: defaultPremises(),
  }
}

/** Estudo de caso do TCC: residência em Paranaguá/PR, bifásica a três condutores. */
export function createCaseStudyForm(base: SimulationForm = createEmptyForm()): SimulationForm {
  return {
    ...base,
    consumption: ['50', '250', '50', '280', '50', '270', '50', '260', '50', '275', '50', '260'],
    connectionType: 'two_phase_three_wires',
    latitude: '-25.52',
    longitude: '-48.51',
    availableArea: '30',
    premises: { ...base.premises, performanceRatio: '0.78', costPerKwp: '4600' },
  }
}

function inRange(value: number | null, min: number, max: number): boolean {
  return value !== null && value >= min && value <= max
}

/** Valida o formulário e devolve mensagens por campo (vazio = válido). */
export function validateForm(form: SimulationForm): FormErrors {
  const errors: FormErrors = {}

  const consumption = form.consumption.map(parseDecimal)
  if (consumption.every((value) => value === null)) {
    errors.consumption = 'Informe ao menos um mês de consumo.'
  } else if (
    consumption.some((value, index) => form.consumption[index]?.trim() !== '' && value === null)
  ) {
    errors.consumption = 'Há valores de consumo inválidos.'
  } else if (consumption.some((value) => value !== null && value < 0)) {
    errors.consumption = 'O consumo não pode ser negativo.'
  }

  if (!inRange(parseDecimal(form.latitude), -90, 90)) {
    errors.latitude = 'Latitude entre −90 e 90.'
  }
  if (!inRange(parseDecimal(form.longitude), -180, 180)) {
    errors.longitude = 'Longitude entre −180 e 180.'
  }

  const area = parseDecimal(form.availableArea)
  if (area === null || area <= 0) {
    errors.availableArea = 'Informe a área útil em m² (maior que zero).'
  }

  if (form.tariffMode === 'manual') {
    const energy = parseDecimal(form.energyTariff)
    if (energy === null || energy <= 0) errors.energyTariff = 'Tarifa em R$/kWh maior que zero.'
    const fioB = parseDecimal(form.tusdFioB)
    if (fioB === null || fioB < 0) errors.tusdFioB = 'Informe a parcela Fio B (R$/kWh).'
  }

  const p = form.premises
  if (!inRange(parseDecimal(p.performanceRatio), 0.01, 1)) {
    errors.performanceRatio = 'Taxa de desempenho entre 0 e 1 (típico: 0,70–0,80).'
  }
  const cost = parseDecimal(p.costPerKwp)
  if (cost === null || cost <= 0) errors.costPerKwp = 'Custo por kWp maior que zero.'
  if (!inRange(parseDecimal(p.discountRatePct), 0, 100)) {
    errors.discountRatePct = 'Taxa de desconto entre 0 e 100%.'
  }
  if (!inRange(parseDecimal(p.degradationRatePct), 0, 99)) {
    errors.degradationRatePct = 'Degradação anual entre 0 e 99%.'
  }
  if (!inRange(parseDecimal(p.analysisYears), 1, 40)) {
    errors.analysisYears = 'Horizonte entre 1 e 40 anos.'
  }
  if (!inRange(parseDecimal(p.installationYear), 2000, 2100)) {
    errors.installationYear = 'Ano entre 2000 e 2100.'
  }
  const minTemp = parseDecimal(p.minAmbientTemp)
  const maxTemp = parseDecimal(p.maxAmbientTemp)
  if (!inRange(minTemp, -30, 30) || !inRange(maxTemp, 10, 60) || minTemp! > maxTemp!) {
    errors.temperatures = 'Temperaturas: mínima entre −30 e 30 °C, máxima entre 10 e 60 °C.'
  }
  const minRatio = parseDecimal(p.minDcAcRatio)
  const maxRatio = parseDecimal(p.maxDcAcRatio)
  if (!inRange(minRatio, 0.01, 2) || !inRange(maxRatio, 0.01, 2) || minRatio! > maxRatio!) {
    errors.dcAcRatio = 'Fator de sobredimensionamento: mínimo ≤ máximo, ambos entre 0 e 2.'
  }

  return errors
}

/** Converte o formulário (já validado) na requisição da API. */
export function toRequest(form: SimulationForm): CompleteSimulationRequest {
  const p = form.premises
  const request: CompleteSimulationRequest = {
    monthly_consumption_kwh: form.consumption
      .map(parseDecimal)
      .filter((value): value is number => value !== null),
    connection_type: form.connectionType,
    location: {
      latitude: parseDecimal(form.latitude) ?? 0,
      longitude: parseDecimal(form.longitude) ?? 0,
    },
    available_area_m2: parseDecimal(form.availableArea) ?? 0,
    module_id: form.moduleId || null,
    tariff_id: form.tariffMode === 'catalog' && form.tariffId ? form.tariffId : null,
    tariff_override:
      form.tariffMode === 'manual'
        ? {
            energy_tariff_brl_kwh: parseDecimal(form.energyTariff) ?? 0,
            tusd_fio_b_brl_kwh: parseDecimal(form.tusdFioB) ?? 0,
          }
        : null,
    premises: {
      installation_year: Math.round(parseDecimal(p.installationYear) ?? new Date().getFullYear()),
      performance_ratio: parseDecimal(p.performanceRatio) ?? 0.78,
      degradation_rate: (parseDecimal(p.degradationRatePct) ?? 0.5) / 100,
      analysis_years: Math.round(parseDecimal(p.analysisYears) ?? 25),
      cost_per_kwp_brl: parseDecimal(p.costPerKwp) ?? 4600,
      discount_rate: (parseDecimal(p.discountRatePct) ?? 10) / 100,
      apply_fio_b: p.applyFioB,
      min_ambient_temp_c: parseDecimal(p.minAmbientTemp) ?? 0,
      max_ambient_temp_c: parseDecimal(p.maxAmbientTemp) ?? 40,
      min_dc_ac_ratio: parseDecimal(p.minDcAcRatio) ?? 0.8,
      max_dc_ac_ratio: parseDecimal(p.maxDcAcRatio) ?? 1.35,
    },
  }
  return request
}
