import { afterEach, describe, expect, it, vi } from 'vitest'

import { api, ApiError, describeError } from './client'

function mockFetch(status: number, body: unknown) {
  const response = new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('api', () => {
  it('devolve o JSON em caso de sucesso', async () => {
    mockFetch(200, { status: 'ok', version: '0.1.0', environment: 'test' })
    await expect(api.health()).resolves.toMatchObject({ status: 'ok' })
  })

  it('converte erro de domínio (422) em ApiError com código', async () => {
    mockFetch(422, {
      detail: 'Todos os meses informados foram faturados pelo custo de disponibilidade.',
      code: 'insufficient_consumption_data',
      details: {},
    })
    const error = await api.health().catch((caught: unknown) => caught)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).code).toBe('insufficient_consumption_data')
    expect(describeError(error)).toContain('custo de disponibilidade')
  })

  it('resume erros de validação do Pydantic em uma mensagem', async () => {
    mockFetch(422, {
      detail: [
        { loc: ['body', 'available_area_m2'], msg: 'Input should be greater than 0' },
        { loc: ['body', 'location', 'latitude'], msg: 'Input should be less than or equal to 90' },
      ],
    })
    const error = (await api.health().catch((caught: unknown) => caught)) as ApiError
    expect(error.code).toBe('validation_error')
    expect(error.message).toContain('available_area_m2: Input should be greater than 0')
    expect(error.message).toContain('location.latitude')
  })

  it('sinaliza falha de rede de forma amigável', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    const error = (await api.health().catch((caught: unknown) => caught)) as ApiError
    expect(error.code).toBe('network_error')
    expect(error.message).toContain('backend')
  })
})
