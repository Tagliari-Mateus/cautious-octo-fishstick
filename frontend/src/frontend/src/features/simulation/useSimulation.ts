/**
 * Executa a simulação e o download do memorial em PDF.
 *
 * Usa transições assíncronas do React 19 para sinalizar o estado pendente sem
 * bibliotecas de gerenciamento de estado.
 */
import { useState, useTransition } from 'react'

import { api, describeError } from '../../api/client'
import type { CompleteSimulationRequest, SimulationResponse } from '../../api/types'

export interface SimulationState {
  result: SimulationResponse | null
  request: CompleteSimulationRequest | null
  error: string | null
  isPending: boolean
  run: (request: CompleteSimulationRequest) => void
}

export function useSimulation(): SimulationState {
  const [result, setResult] = useState<SimulationResponse | null>(null)
  const [request, setRequest] = useState<CompleteSimulationRequest | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isPending, startTransition] = useTransition()

  function run(next: CompleteSimulationRequest) {
    startTransition(async () => {
      setError(null)
      try {
        const response = await api.simulate(next)
        startTransition(() => {
          setResult(response)
          setRequest(next)
        })
      } catch (caught) {
        startTransition(() => setError(describeError(caught)))
      }
    })
  }

  return { result, request, error, isPending, run }
}

export interface ReportDownloadState {
  error: string | null
  isPending: boolean
  download: (request: CompleteSimulationRequest) => void
}

/** Baixa o PDF via POST e dispara o download no navegador (sem bibliotecas). */
export function useReportDownload(): ReportDownloadState {
  const [error, setError] = useState<string | null>(null)
  const [isPending, startTransition] = useTransition()

  function download(request: CompleteSimulationRequest) {
    startTransition(async () => {
      setError(null)
      try {
        const blob = await api.simulateReport(request)
        const url = URL.createObjectURL(blob)
        const anchor = document.createElement('a')
        anchor.href = url
        anchor.download = 'memorial-de-calculo.pdf'
        document.body.append(anchor)
        anchor.click()
        anchor.remove()
        URL.revokeObjectURL(url)
      } catch (caught) {
        startTransition(() => setError(describeError(caught)))
      }
    })
  }

  return { error, isPending, download }
}
