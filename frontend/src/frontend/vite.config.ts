/// <reference types="vitest/config" />
import babel from '@rolldown/plugin-babel'
import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Em desenvolvimento, as chamadas a /api e /health são encaminhadas ao backend
// (sem CORS). No contêiner, VITE_PROXY_TARGET aponta para http://api:8000.
const proxyTarget = process.env.VITE_PROXY_TARGET ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [
    react(),
    // React Compiler (plugin oficial via Babel): memoização automática de
    // componentes e hooks — por isso o código não usa useMemo/useCallback.
    babel({ presets: [reactCompilerPreset()] }),
  ],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': { target: proxyTarget, changeOrigin: true },
      '/health': { target: proxyTarget, changeOrigin: true },
    },
  },
  build: {
    sourcemap: false,
    target: 'es2023',
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
