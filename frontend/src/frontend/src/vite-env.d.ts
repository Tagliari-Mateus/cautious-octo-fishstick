/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Origem da API quando não se usa o proxy (ex.: https://api.exemplo.com). */
  readonly VITE_API_BASE_URL?: string
  readonly VITE_APP_VERSION?: string
}
