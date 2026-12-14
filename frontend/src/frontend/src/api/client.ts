/**
 * Cliente HTTP mínimo da API (fetch nativo, sem dependências).
 *
 * As rotas são relativas: em desenvolvimento o Vite encaminha `/api` ao backend
 * e em produção o nginx faz o mesmo. `VITE_API_BASE_URL` permite apontar para
 * outra origem quando necessário.
 */
import type {
  ConnectionTypeInfo,
  HealthResponse,
  Inverter,
  IrradianceResult,
  PVModule,
  SimulationRequest,
  SimulationResponse,
  Tariff,
} from './types'

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

/** Erro da API já com mensagem em português pronta para exibição. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: Record<string, unknown>

  constructor(
    message: string,
    status: number,
    code = 'error',
    details: Record<string, unknown> = {},
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

interface ValidationIssue {
  loc?: (string | number)[]
  msg: string
}

/** Converte a resposta de erro do FastAPI (domínio ou validação) em `ApiError`. */
async function toApiError(response: Response): Promise<ApiError> {
  let body: unknown = null
  try {
    body = await response.json()
  } catch {
    // corpo vazio ou não JSON
  }
  if (body && typeof body === 'object' && 'detail' in body) {
    const { detail, code, details } = body as {
      detail: unknown
      code?: string
      details?: Record<string, unknown>
    }
    if (typeof detail === 'string') {
      return new ApiError(detail, response.status, code ?? 'error', details ?? {})
    }
    if (Array.isArray(detail)) {
      const messages = (detail as ValidationIssue[]).map((issue) => {
        const location = (issue.loc ?? []).filter((part) => part !== 'body').join('.')
        return location ? `${location}: ${issue.msg}` : issue.msg
      })
      return new ApiError(
        `Dados inválidos — ${messages.join('; ')}`,
        response.status,
        'validation_error',
      )
    }
  }
  return new ApiError(`Falha na comunicação com a API (HTTP ${response.status}).`, response.status)
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json, application/pdf',
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...init.headers,
      },
    })
  } catch {
    throw new ApiError(
      'Não foi possível conectar à API. Verifique se o backend está em execução.',
      0,
      'network_error',
    )
  }
  if (!response.ok) throw await toApiError(response)
  return response
}

async function getJson<T>(path: string): Promise<T> {
  return (await send(path)).json() as Promise<T>
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  return (await send(path, { method: 'POST', body: JSON.stringify(body) })).json() as Promise<T>
}

export const api = {
  health: () => getJson<HealthResponse>('/health'),
  connectionTypes: () => getJson<ConnectionTypeInfo[]>('/api/v1/catalog/connection-types'),
  modules: () => getJson<PVModule[]>('/api/v1/catalog/modules'),
  inverters: () => getJson<Inverter[]>('/api/v1/catalog/inverters'),
  tariffs: () => getJson<Tariff[]>('/api/v1/catalog/tariffs'),
  irradiance: (latitude: number, longitude: number) =>
    getJson<IrradianceResult>(
      `/api/v1/irradiance?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`,
    ),
  simulate: (request: SimulationRequest) =>
    postJson<SimulationResponse>('/api/v1/simulations', request),
  simulateReport: async (request: SimulationRequest): Promise<Blob> => {
    const response = await send('/api/v1/simulations/report', {
      method: 'POST',
      body: JSON.stringify(request),
    })
    return response.blob()
  },
}

/** Mensagem apresentável para qualquer erro capturado. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof Error) return error.message
  return 'Erro inesperado.'
}
