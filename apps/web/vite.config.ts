import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwind from '@tailwindcss/vite'
import { readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { resolve } from 'node:path'
import type { ClientRequest, IncomingMessage } from 'node:http'

// Keep the API credential out of the web bundle and reject foreign browser requests.
function authenticate(proxy: ClientRequest, req: IncomingMessage) {
  const { origin, host } = req.headers
  if (
    host !== '127.0.0.1:5173' ||
    (origin && origin !== 'http://127.0.0.1:5173') ||
    (req.headers.upgrade
      ? origin !== 'http://127.0.0.1:5173'
      : req.headers['sec-fetch-site'] !== 'same-origin') ||
    (!req.headers.upgrade && req.headers['x-snx-client'] !== 'web')
  ) {
    proxy.removeHeader('x-snx-session')
    return
  }
  try {
    proxy.setHeader('x-snx-session', readFileSync(resolve(homedir(), '.harness/session'), 'utf8'))
  } catch {
    proxy.removeHeader('x-snx-session')
  }
}
export default defineConfig({
  plugins: [vue(), tailwind()],
  resolve: { alias: { '@': resolve(import.meta.dirname, 'src') } },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    cors: false,
    fs: { allow: [import.meta.dirname, resolve(import.meta.dirname, '../../node_modules')] },
    proxy: {
      '/api/v1/': {
        target: 'http://127.0.0.1:8765',
        ws: true,
        configure(proxy) {
          proxy.on('proxyReq', authenticate)
          proxy.on('proxyReqWs', authenticate)
        },
      },
    },
  },
})
