/** Carrega os catálogos necessários ao formulário (tipos de ligação, módulos e tarifas). */
import { useEffect, useState } from 'react'

import { api, describeError } from '../../api/client'
import type { ConnectionTypeInfo, PVModule, Tariff } from '../../api/types'

export interface Catalog {
  connectionTypes: ConnectionTypeInfo[]
  modules: PVModule[]
  tariffs: Tariff[]
}

type CatalogState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; catalog: Catalog }

export function useCatalog(): CatalogState & { reload: () => void } {
  const [state, setState] = useState<CatalogState>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false
    Promise.all([api.connectionTypes(), api.modules(), api.tariffs()])
      .then(([connectionTypes, modules, tariffs]) => {
        if (!cancelled)
          setState({ status: 'ready', catalog: { connectionTypes, modules, tariffs } })
      })
      .catch((error: unknown) => {
        if (!cancelled) setState({ status: 'error', message: describeError(error) })
      })
    return () => {
      cancelled = true
    }
  }, [attempt])

  function reload() {
    setState({ status: 'loading' })
    setAttempt((n) => n + 1)
  }

  return { ...state, reload }
}
