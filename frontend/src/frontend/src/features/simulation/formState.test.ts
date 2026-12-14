import { describe, expect, it } from 'vitest'

import { createCaseStudyForm, createEmptyForm, toRequest, validateForm } from './formState'

describe('validateForm', () => {
  it('exige consumo, coordenadas e área', () => {
    const errors = validateForm(createEmptyForm())
    expect(errors.consumption).toBeDefined()
    expect(errors.latitude).toBeDefined()
    expect(errors.longitude).toBeDefined()
    expect(errors.availableArea).toBeDefined()
  })

  it('aceita o estudo de caso do TCC', () => {
    expect(validateForm(createCaseStudyForm())).toEqual({})
  })

  it('valida a tarifa manual e a faixa da taxa de desempenho', () => {
    const form = createCaseStudyForm()
    form.tariffMode = 'manual'
    form.premises.performanceRatio = '1.5'
    const errors = validateForm(form)
    expect(errors.energyTariff).toBeDefined()
    expect(errors.tusdFioB).toBeDefined()
    expect(errors.performanceRatio).toBeDefined()
  })
})

describe('toRequest', () => {
  it('ignora meses vazios e converte percentuais em frações', () => {
    const form = createCaseStudyForm()
    form.consumption[11] = ''
    form.premises.discountRatePct = '8'
    form.premises.degradationRatePct = '0,5'
    form.premises.applyFioB = false

    const request = toRequest(form)

    expect(request.monthly_consumption_kwh).toHaveLength(11)
    expect(request.connection_type).toBe('two_phase_three_wires')
    expect(request.location).toEqual({ latitude: -25.52, longitude: -48.51 })
    expect(request.available_area_m2).toBe(30)
    expect(request.tariff_override).toBeNull()
    expect(request.premises?.discount_rate).toBeCloseTo(0.08)
    expect(request.premises?.degradation_rate).toBeCloseTo(0.005)
    expect(request.premises?.apply_fio_b).toBe(false)
  })

  it('envia a tarifa informada pelo usuário quando o modo é manual', () => {
    const form = createCaseStudyForm()
    form.tariffMode = 'manual'
    form.energyTariff = '1,0293'
    form.tusdFioB = '0.27'
    const request = toRequest(form)
    expect(request.tariff_id).toBeNull()
    expect(request.tariff_override).toEqual({
      energy_tariff_brl_kwh: 1.0293,
      tusd_fio_b_brl_kwh: 0.27,
    })
  })
})
