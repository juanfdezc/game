import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

// Genera dist/_headers (formato de Cloudflare Pages) con cabeceras de seguridad.
// La CSP solo permite conectar con la API configurada en VITE_API_URL.
function cabecerasCloudflare(apiUrl) {
  const api = new URL(apiUrl).origin
  const csp = [
    "default-src 'self'",
    `connect-src 'self' ${api}`,
    `img-src 'self' https: data: ${api}`,
    "style-src 'self' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "script-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join('; ')
  return {
    name: 'cabeceras-cloudflare',
    apply: 'build',
    generateBundle() {
      this.emitFile({
        type: 'asset',
        fileName: '_headers',
        source: `/*
  Content-Security-Policy: ${csp}
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Strict-Transport-Security: max-age=31536000

/assets/*
  Cache-Control: public, max-age=31536000, immutable
`,
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  return {
    plugins: [vue(), cabecerasCloudflare(env.VITE_API_URL || 'http://127.0.0.1:5001')],
  }
})
