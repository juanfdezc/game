// Compara dos capturas píxel a píxel (para comprobar que el diseño no ha cambiado).
// Uso: node comparar.mjs a.png b.png [diferencias.png]
// Si se indica un tercer fichero, guarda una imagen con las diferencias en rojo.
import { readFileSync, writeFileSync } from 'node:fs'
import { chromium } from 'playwright'

const [a, b, salida] = process.argv.slice(2)
const browser = await chromium.launch()
const page = await browser.newPage()
const res = await page.evaluate(async ([a, b]) => {
  const load = (src) => new Promise((r) => { const i = new Image(); i.onload = () => r(i); i.src = src })
  const [ia, ib] = await Promise.all([load(a), load(b)])
  if (ia.width !== ib.width || ia.height !== ib.height) {
    return { texto: `tamaño distinto ${ia.width}x${ia.height} vs ${ib.width}x${ib.height}` }
  }
  const pixeles = (img) => {
    const cv = document.createElement('canvas')
    cv.width = img.width
    cv.height = img.height
    const ctx = cv.getContext('2d')
    ctx.drawImage(img, 0, 0)
    return ctx.getImageData(0, 0, cv.width, cv.height).data
  }
  const da = pixeles(ia)
  const db = pixeles(ib)
  const out = document.createElement('canvas')
  out.width = ia.width
  out.height = ia.height
  const octx = out.getContext('2d')
  const od = octx.createImageData(ia.width, ia.height)
  let diff = 0
  for (let i = 0; i < da.length; i += 4) {
    const distinto = Math.abs(da[i] - db[i]) + Math.abs(da[i + 1] - db[i + 1]) + Math.abs(da[i + 2] - db[i + 2]) > 30
    if (distinto) diff++
    od.data[i] = distinto ? 255 : da[i] / 4
    od.data[i + 1] = distinto ? 0 : da[i + 1] / 4
    od.data[i + 2] = distinto ? 0 : da[i + 2] / 4
    od.data[i + 3] = 255
  }
  octx.putImageData(od, 0, 0)
  const total = da.length / 4
  return {
    texto: `${diff} píxeles distintos de ${total} (${((100 * diff) / total).toFixed(3)}%)`,
    imagen: out.toDataURL(),
  }
}, [a, b].map((f) => 'data:image/png;base64,' + readFileSync(f).toString('base64')))

console.log(res.texto)
if (salida && res.imagen) writeFileSync(salida, Buffer.from(res.imagen.split(',')[1], 'base64'))
await browser.close()
