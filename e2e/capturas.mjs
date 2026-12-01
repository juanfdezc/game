/**
 * Recorre la aplicación de videojuegos de extremo a extremo con Playwright y guarda
 * una captura numerada de cada pantalla y de cada paso del proceso.
 *
 * Uso:
 *   FRONT_URL=http://localhost:5173 OUT_DIR=../docs/capturas/01-local \
 *   ADMIN_USER=admin ADMIN_PASSWORD=... node capturas.mjs
 *
 * Variables opcionales:
 *   API_URL     URL del backend (para capturar /api/health y el JSON del juego creado)
 *   HEADED=1    abre el navegador visible
 *
 * Las credenciales se leen SOLO del entorno; nunca se escriben en el código ni en las capturas
 * (el campo contraseña es type=password y se ve como puntos).
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'

const here = dirname(fileURLToPath(import.meta.url))
const FRONT_URL = (process.env.FRONT_URL || 'http://localhost:5173').replace(/\/$/, '')
const API_URL = (process.env.API_URL || '').replace(/\/$/, '')
const OUT_DIR = resolve(here, process.env.OUT_DIR || '../docs/capturas/local')
const USER = process.env.ADMIN_USER || 'admin'
const PASSWORD = process.env.ADMIN_PASSWORD
const IMAGEN = resolve(here, 'fixtures/portada-prueba.png')
const NOMBRE = `Juego de prueba E2E ${Date.now().toString().slice(-5)}`

if (!PASSWORD) {
  console.error('Falta ADMIN_PASSWORD en el entorno')
  process.exit(1)
}
mkdirSync(OUT_DIR, { recursive: true })

let n = 0
const log = []
async function captura(page, nombre, descripcion, opts = {}) {
  n += 1
  const fichero = `${String(n).padStart(2, '0')}-${nombre}.png`
  await page.evaluate(() => document.fonts.ready) // evita capturar con la fuente de reserva
  // Espera a que terminen de cargar las imágenes visibles (CDN en frío, PNG grandes...)
  await page
    .waitForFunction(
      () =>
        [...document.images]
          .filter((img) => {
            const r = img.getBoundingClientRect()
            return r.bottom > 0 && r.top < innerHeight && r.width > 0
          })
          .every((img) => img.complete),
      null,
      { timeout: 15_000 },
    )
    .catch(() => {})
  await page.waitForTimeout(opts.espera ?? 400) // deja terminar transiciones CSS
  await page.screenshot({ path: join(OUT_DIR, fichero), fullPage: opts.fullPage ?? false })
  log.push(`| ${n} | \`${fichero}\` | ${descripcion} |`)
  console.log(`  📸 ${fichero} — ${descripcion}`)
}

const browser = await chromium.launch({ headless: !process.env.HEADED })
const context = await browser.newContext({ viewport: { width: 1366, height: 900 }, locale: 'es-ES' })
const page = await context.newPage()
const erroresConsola = []
page.on('console', (m) => m.type() === 'error' && erroresConsola.push(m.text()))
page.on('pageerror', (e) => erroresConsola.push(e.message))

try {
  // ---------- Backend ----------
  if (API_URL) {
    await page.goto(`${API_URL}/api/health`, { timeout: 120_000 })
    await captura(page, 'backend-health', `Backend operativo: \`GET ${API_URL}/api/health\``)
  }

  // ---------- Catálogo público ----------
  await page.goto(FRONT_URL, { timeout: 120_000 })
  await page.locator('.game-card').first().waitFor({ timeout: 120_000 }) // Render free puede tardar en despertar
  await captura(page, 'portada', 'Portada: cabecera, estadísticas y buscador (sin sesión)')
  await captura(page, 'catalogo-completo', 'Página completa: catálogo, Memory y keywords', { fullPage: true })

  const buscador = page.getByPlaceholder('Buscar videojuegos por nombre o descripción...')
  await buscador.fill('zelda')
  await captura(page, 'busqueda-zelda', 'Búsqueda por texto ("zelda") filtrando en cliente')
  await buscador.fill('xyz-no-existe')
  await captura(page, 'busqueda-sin-resultados', 'Búsqueda sin resultados')
  await buscador.fill('')

  await page.locator('.search-filter__select').selectOption('nombre')
  await captura(page, 'orden-nombre', 'Orden alfabético (A-Z)')
  await page.locator('.search-filter__select').selectOption('antiguos')
  await captura(page, 'orden-antiguos', 'Orden por año: más antiguos primero')
  await page.locator('.search-filter__select').selectOption('recientes')

  // ---------- Memory ----------
  const memory = page.locator('.memory-game')
  await memory.scrollIntoViewIfNeeded()
  await captura(page, 'memory-inicio', 'Minijuego Memory al inicio')
  const cartas = memory.locator('.memory-card')
  await cartas.nth(0).click()
  await cartas.nth(1).click()
  await captura(page, 'memory-jugada', 'Memory tras voltear dos cartas', { espera: 300 })

  await page.locator('.keywords').scrollIntoViewIfNeeded()
  await captura(page, 'keywords', 'Keywords generadas automáticamente a partir del catálogo')
  await page.evaluate(() => window.scrollTo(0, 0))

  // ---------- Login ----------
  await page.getByRole('button', { name: /Iniciar sesión/ }).click()
  await captura(page, 'login-modal', 'Modal de inicio de sesión')
  const modal = page.locator('.modal__box')
  await modal.getByLabel('Usuario').fill(USER)
  await modal.getByLabel('Contraseña').fill('contraseña-incorrecta')
  await modal.getByRole('button', { name: /Entrar|Iniciar/ }).click()
  await modal.locator('.modal__error').waitFor()
  await captura(page, 'login-error', 'Login con contraseña errónea → "Credenciales incorrectas"')
  await modal.getByLabel('Contraseña').fill(PASSWORD)
  await modal.getByRole('button', { name: /Entrar|Iniciar/ }).click()
  await page.getByRole('button', { name: '+ Añadir juego' }).waitFor()
  await captura(page, 'sesion-iniciada', 'Sesión iniciada: aparecen Añadir / Editar / Eliminar')

  // ---------- Crear con imagen subida ----------
  await page.getByRole('button', { name: '+ Añadir juego' }).click()
  await captura(page, 'form-anadir-vacio', 'Formulario "Añadir videojuego" vacío')
  const form = page.locator('.modal__box')
  await form.getByLabel('Nombre').fill(NOMBRE)
  await form.getByLabel('Descripción').fill('Juego creado automáticamente por la prueba E2E con Playwright.')
  await form.getByLabel('Año').fill('2026')
  await form.getByLabel('Sitio web').fill('https://example.com')
  await form.locator('input[type=file]').setInputFiles(IMAGEN)
  await captura(page, 'form-anadir-relleno', 'Formulario relleno con imagen subida desde el ordenador')
  await form.getByRole('button', { name: 'Guardar' }).click()
  await form.waitFor({ state: 'detached', timeout: 60_000 })
  await buscador.fill(NOMBRE)
  const tarjeta = page.locator('.game-card', { hasText: NOMBRE })
  await tarjeta.locator('img').evaluate((img) =>
    img.complete && img.naturalWidth ? null : new Promise((r) => { img.onload = r; img.onerror = r }),
  )
  await captura(page, 'juego-creado', 'Juego creado: aparece en el catálogo con la imagen subida')

  const imagenUrl = await tarjeta.locator('img').getAttribute('src')
  console.log(`  🖼️  URL de la imagen: ${imagenUrl}`)
  const imgPage = await context.newPage()
  await imgPage.goto(imagenUrl)
  await captura(imgPage, 'imagen-almacenada', `La imagen se sirve desde el almacenamiento: \`${new URL(imagenUrl).host}\``)
  await imgPage.close()

  if (API_URL) {
    const juegos = await (await page.request.get(`${API_URL}/api/games?q=${encodeURIComponent(NOMBRE)}`)).json()
    const apiPage = await context.newPage()
    await apiPage.goto(`${API_URL}/api/games/${juegos[0].id}`)
    await captura(apiPage, 'api-juego-creado', 'JSON del juego en la API (columna `imagen` con la URL persistente)')
    await apiPage.close()
  }

  // ---------- Editar ----------
  await tarjeta.getByRole('button', { name: 'Editar' }).click()
  await captura(page, 'form-editar', 'Formulario de edición con los datos actuales')
  await page.locator('.modal__box').getByLabel('Año').fill('2020')
  await page.locator('.modal__box').getByRole('button', { name: 'Guardar' }).click()
  await page.locator('.modal__box').waitFor({ state: 'detached' })
  await tarjeta.locator('.game-card__year', { hasText: '2020' }).waitFor()
  await captura(page, 'juego-editado', 'Juego editado: el año cambia a 2020')

  // ---------- Validación (seguridad) ----------
  await tarjeta.getByRole('button', { name: 'Editar' }).click()
  await page.locator('.modal__box').getByLabel('Sitio web').evaluate((el) => (el.type = 'text')) // salta la validación HTML
  await page.locator('.modal__box').getByLabel('Sitio web').fill('javascript:alert(document.domain)')
  await page.locator('.modal__box').getByRole('button', { name: 'Guardar' }).click()
  const rechazada = await page.locator('.modal__error').waitFor({ timeout: 10_000 }).then(() => true, () => false)
  if (rechazada) {
    await captura(page, 'validacion-url-peligrosa', 'El backend rechaza un enlace `javascript:` (protección XSS)')
    await page.locator('.modal__box').getByRole('button', { name: 'Cancelar' }).click()
  } else {
    await captura(page, 'VULNERABLE-url-javascript', 'VULNERABLE: el backend acepta y guarda un enlace `javascript:` (XSS almacenado)')
  }

  // ---------- Eliminar ----------
  await tarjeta.getByRole('button', { name: 'Eliminar' }).click()
  await captura(page, 'eliminar-confirmacion', 'Confirmación de borrado dentro de la tarjeta')
  await tarjeta.getByRole('button', { name: 'Sí' }).click()
  await tarjeta.waitFor({ state: 'detached' })
  await captura(page, 'juego-eliminado', 'Juego eliminado: ya no aparece en la búsqueda')
  await buscador.fill('')

  // ---------- Persistencia y logout ----------
  await page.reload()
  await page.locator('.game-card').first().waitFor({ timeout: 60_000 })
  await captura(page, 'recarga-persistencia', 'Tras recargar (F5) la sesión y los datos persisten')
  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  await captura(page, 'sesion-cerrada', 'Sesión cerrada: desaparecen los botones de administración')

  // ---------- Responsive ----------
  await page.setViewportSize({ width: 390, height: 844 })
  await page.evaluate(() => window.scrollTo(0, 0))
  await captura(page, 'movil', 'Vista móvil (390 px)')
} catch (e) {
  await captura(page, 'ERROR', `Fallo: ${e.message.split('\n')[0]}`).catch(() => {})
  console.error(e)
  process.exitCode = 1
} finally {
  writeFileSync(
    join(OUT_DIR, 'README.md'),
    `# Capturas — ${FRONT_URL}\n\nGeneradas con \`e2e/capturas.mjs\` el ${new Date().toISOString()}.\n\n` +
      `| # | Fichero | Paso |\n|---|---|---|\n${log.join('\n')}\n\n` +
      `Errores de consola: ${erroresConsola.length ? '\n\n```\n' + erroresConsola.join('\n') + '\n```' : 'ninguno'}\n`,
  )
  await browser.close()
}
console.log(`\n${n} capturas en ${OUT_DIR}${erroresConsola.length ? ` — ${erroresConsola.length} errores de consola` : ''}`)
