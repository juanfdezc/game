# Capturas del proceso (Playwright)

Generadas con [`e2e/capturas.mjs`](../../e2e/capturas.mjs): el mismo recorrido de 26 pasos en cada entorno
(catálogo, búsqueda, orden, Memory, keywords, login erróneo/correcto, alta con imagen subida, edición,
intento de XSS, borrado, persistencia tras F5, cierre de sesión y vista móvil). Cada carpeta tiene su
`README.md` con la descripción de cada captura.

| Carpeta | Entorno |
|---|---|
| [`00-original-local/`](00-original-local/) | Código **original** en local (docker-compose). La captura `21-VULNERABLE-…` muestra que aceptaba un enlace `javascript:` (XSS). |
| [`01-local-modificado/`](01-local-modificado/) | Código **modificado** en local; frontend servido con `wrangler pages dev` (cabeceras reales de Cloudflare). Mismo diseño: 0 píxeles distintos con `e2e/comparar.mjs`. |
| [`02-local-supabase/`](02-local-supabase/) | Backend en modo producción contra **Supabase** (Postgres + Storage): la imagen subida se sirve desde `*.supabase.co`. |
| [`03-produccion/`](03-produccion/) | **Producción**: https://videojuegos-portal.pages.dev + https://videojuegos-api-4se1.onrender.com + Supabase. 0 píxeles distintos con el original. |
