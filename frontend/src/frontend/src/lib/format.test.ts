import { describe, expect, it } from 'vitest'

import { formatCurrency, formatNumber, formatPercent, formatYears, parseDecimal } from './format'

describe('formatNumber', () => {
  it('usa vírgula decimal e ponto de milhar', () => {
    expect(formatNumber(10764)).toBe('10.764,00')
    expect(formatNumber(2.3175, 3)).toBe('2,318')
    expect(formatNumber(4, 0)).toBe('4')
  })

  it('representa valores ausentes ou infinitos com travessão', () => {
    expect(formatNumber(null)).toBe('—')
    expect(formatNumber(Number.POSITIVE_INFINITY)).toBe('—')
  })
})

describe('formatCurrency / formatPercent / formatYears', () => {
  it('formata reais, percentuais e anos', () => {
    expect(formatCurrency(10764).replace(/\s/g, ' ')).toBe('R$ 10.764,00')
    expect(formatPercent(0.186)).toBe('18,6%')
    expect(formatYears(4.04)).toBe('4,0 anos')
    expect(formatYears(1)).toBe('1,0 ano')
  })
})

describe('parseDecimal', () => {
  it('aceita ponto ou vírgula como separador decimal', () => {
    expect(parseDecimal('0.78')).toBe(0.78)
    expect(parseDecimal('0,78')).toBe(0.78)
    expect(parseDecimal('1.234,5')).toBe(1234.5)
    expect(parseDecimal(' 265,83 ')).toBe(265.83)
  })

  it('devolve null para vazio ou inválido', () => {
    expect(parseDecimal('')).toBeNull()
    expect(parseDecimal('abc')).toBeNull()
  })
})
