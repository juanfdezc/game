# Despliegue alternativo: Cloudflare + Render + Supabase (planes gratuitos)

Arquitectura alternativa a la máquina virtual de Google Cloud. El código sigue funcionando igual en local
con `docker-compose` (valores por defecto sin cambios); todo lo nuevo se activa con variables de entorno.

| Pieza | URL |
|---|---|
| Frontend (Cloudflare Pages) | https://videojuegos-portal.pages.dev |
| Backend (Render, plan free) | https://videojuegos-api-4se1.onrender.com (`/api/health`) |
| BD + imágenes (Supabase, plan free) | proyecto `practica2-videojuegos`, región `eu-central-1` |

> La primera visita tras 15 min sin uso tarda ~30-60 s: Render free despierta el backend (la web muestra
> "El servidor se está despertando…").

```
Navegador
   │  HTML/JS/CSS estáticos + /images/*.jpg (portadas de ejemplo)
   ├──────────────► Cloudflare Pages      (3-frontend-juegos/dist, cabeceras de seguridad en _headers)
   │
   │  fetch https://…onrender.com/api/…  (CORS: solo el dominio de Pages)
   └──────────────► Render Web Service    (Flask + gunicorn, plan free)
                        ├── PostgreSQL ──► Supabase Postgres   (pooler IPv4 :6543, sslmode=require,
                        │                                       rol de mínimo privilegio "videojuegos_app")
                        └── imágenes ───► Supabase Storage     (bucket público "juegos-imagenes";
                                                                el backend sube con la clave secreta)
```

## 1. Qué cambia y por qué

| Problema en la nube gratuita | Solución |
|---|---|
| El disco de Render es efímero (se borra en cada despliegue/reinicio) | `STORAGE_BACKEND=supabase`: las imágenes van a Supabase Storage (`2-backend-flask/storage.py`). En local sigue `uploads/`. |
| La conexión directa a Supabase es solo IPv6 y Render solo sale por IPv4 | Se usa el **pooler** (Supavisor) `aws-0-eu-central-1.pooler.supabase.com:6543`. |
| Supabase publica el esquema `public` por su API REST con la clave anónima | `sql/supabase/03_seguridad.sql`: RLS activado, permisos retirados a `anon`/`authenticated`. |
| El backend no debe usar el superusuario `postgres` | Rol `videojuegos_app`: solo `SELECT/INSERT/UPDATE/DELETE` en `juegos` y `SELECT/INSERT` en `usuarios`. No puede borrar tablas ni usuarios. |
| `python app.py` (servidor de desarrollo, `debug=True`) no vale en producción | `gunicorn` + comando `flask --app app init-admin` (idempotente) en el arranque. |
| Render free se duerme tras 15 min y tarda ~30-60 s en despertar | `VITE_API_TIMEOUT=70000` y aviso "El servidor se está despertando…" tras 4 s de carga. |
| `/api/health` para el health check de Render | Nuevo endpoint que también comprueba la conexión a la BD. |

## 2. Variables de entorno

### Backend (Render → Environment)

| Variable | Valor | ¿Secreta? |
|---|---|---|
| `APP_ENV` | `production` (activa las comprobaciones de arranque) | no |
| `DATABASE_URL` | `postgresql://videojuegos_app.<ref>:<contraseña>@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require` | **sí** |
| `JWT_SECRET` | aleatorio ≥ 32 caracteres (`generateValue` en `render.yaml`) | **sí** |
| `ADMIN_USER` / `ADMIN_PASSWORD` | `admin` / aleatoria ≥ 12 caracteres | **sí** (la contraseña) |
| `CORS_ORIGINS` | `https://<proyecto>.pages.dev` (separar varios con comas) | no |
| `TRUST_PROXY` | `1` | no |
| `STORAGE_BACKEND` | `supabase` | no |
| `SUPABASE_URL` | `https://<ref>.supabase.co` | no |
| `SUPABASE_SECRET_KEY` | `sb_secret_…` (Supabase → Project Settings → API Keys) | **sí** |
| `SUPABASE_BUCKET` | `juegos-imagenes` | no |

Con `APP_ENV=production` el backend **se niega a arrancar** si `JWT_SECRET` es corto, si `ADMIN_PASSWORD`
es la de ejemplo o corta, si falta `DATABASE_URL` o si `CORS_ORIGINS` contiene `*` u orígenes `http://` no locales.

### Frontend (Cloudflare Pages → Settings → Variables, en tiempo de *build*)

| Variable | Valor |
|---|---|
| `VITE_API_URL` | `https://<servicio>.onrender.com` |
| `VITE_API_TIMEOUT` | `70000` |
| `NODE_VERSION` | `22` |

No son secretos: Vite los incrusta en el JavaScript público. **Nunca** poner claves de Supabase en el frontend.

## 3. Pasos de despliegue

### 3.1 Supabase (hecho con el conector de Supabase)

1. Proyecto gratuito `practica2-videojuegos` en `eu-central-1` (Frankfurt).
2. Ejecutar en orden: `sql/01_schema.sql`, `sql/02_seed.sql` (15 juegos) y `sql/supabase/03_seguridad.sql`.
3. Asignar contraseña al rol `videojuegos_app`. Para que la contraseña en claro no salga de la máquina,
   se genera localmente y a Supabase solo se envía su *verificador* SCRAM:
   `ALTER ROLE videojuegos_app PASSWORD 'SCRAM-SHA-256$4096:…';`
   (alternativa sencilla: `ALTER ROLE videojuegos_app PASSWORD '<aleatoria>';` desde el SQL Editor).
4. Copiar la *secret key* (`sb_secret_…`) de Project Settings → API Keys.
5. Comprobar el asesor de seguridad (Advisors → Security): sin avisos.

### 3.2 Render (backend)

1. Render → **New → Blueprint** → seleccionar este repositorio (usa `render.yaml`, plan `free`).
2. Rellenar las variables `sync: false`: `DATABASE_URL`, `ADMIN_PASSWORD`, `SUPABASE_URL`,
   `SUPABASE_SECRET_KEY`, `CORS_ORIGINS` (de momento la URL de Pages; se puede editar después).
3. Esperar a que `https://<servicio>.onrender.com/api/health` devuelva `{"status":"ok"}`.

### 3.3 Cloudflare Pages (frontend)

Proyecto `videojuegos-portal` **conectado a GitHub**: cada `git push` a `main` compila y publica el frontend
(igual que Render con el backend). Configuración (Settings → Build):

| Campo | Valor |
|---|---|
| Root directory | `3-frontend-juegos` |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Variables (Production, texto) | `VITE_API_URL=https://videojuegos-api-4se1.onrender.com`, `VITE_API_TIMEOUT=70000`, `NODE_VERSION=22` |

> ⚠️ **Antes de conectar Git hay que rellenar estos campos.** Si se conecta con la configuración vacía,
> Cloudflare publica la **raíz del repositorio sin compilar** (código fuente, docs…) y la web deja de
> funcionar. Ocurrió una vez durante este despliegue: se hizo *rollback* al despliegue bueno, se configuró
> el build, se relanzó y se borró el despliegue erróneo. Ningún secreto estuvo expuesto (no hay secretos en
> el repo), pero las pocas URLs que se pidieron en ese intervalo pueden seguir en la caché del borde de
> Cloudflare hasta 7 días (`s-maxage=604800`; en `*.pages.dev` no se puede purgar).

Despliegue manual alternativo (sin Git), por ejemplo para probar una build local:

```bash
cd 3-frontend-juegos
VITE_API_URL=https://videojuegos-api-4se1.onrender.com VITE_API_TIMEOUT=70000 \
  npm run build && npx wrangler pages deploy dist --project-name videojuegos-portal --branch main
```

Después, `CORS_ORIGINS=https://videojuegos-portal.pages.dev` en Render (sin barra final; en producción el
backend no arranca si falta o es inválida).

## 4. Límites de los planes gratuitos

| Servicio | Límite relevante |
|---|---|
| Cloudflare Pages | 500 builds/mes, ancho de banda ilimitado para estáticos. |
| Render free | 750 h/mes, 512 MB RAM, se duerme tras 15 min sin tráfico, disco efímero. |
| Supabase free | 500 MB de BD, 1 GB de Storage, 2 proyectos activos; **se pausa tras 7 días sin actividad** (se reactiva desde el panel). |

Ningún servicio requiere plan de pago; no se ha contratado nada.

## 5. Revisión de seguridad

| # | Hallazgo | Gravedad | Corrección | Prueba |
|---|---|---|---|---|
| 1 | Tablas expuestas por la API REST de Supabase (hashes de `usuarios` legibles con la clave anónima) | Alta | RLS + `REVOKE` a `anon`/`authenticated` | `curl` con la clave publicable → `permission denied`; asesor de Supabase sin avisos |
| 2 | `JWT_SECRET="dev-secret"` y `ADMIN_PASSWORD="admin1234"` por defecto si faltan | Alta | Arranque bloqueado en `APP_ENV=production` | El backend no arranca con valores débiles |
| 3 | XSS almacenado: `url`/`imagen` aceptaban `javascript:` y se pintaban en `href` | Media | Solo `http(s)://` (y `/images/<fichero>` para `imagen`) + longitudes máximas | `test_api.py` y captura `21-validacion-url-peligrosa.png` (frente a `21-VULNERABLE-…` en el original) |
| 4 | Login sin límite de intentos (fuerza bruta) | Media | Flask-Limiter: 10/min y 50/h por IP | `TEST_RATE_LIMIT=1 python tests/test_api.py` → 429 |
| 5 | La subida solo miraba la extensión | Media | Se valida la firma real del fichero (PNG/JPEG/GIF/WebP) | `.png` con HTML dentro → 400 |
| 6 | Backend con superusuario de BD | Media | Rol `videojuegos_app` de mínimo privilegio | `DROP TABLE` → `must be owner`; `DELETE FROM usuarios` → `permission denied` |
| 7 | Sin cabeceras de seguridad | Baja | Backend: `nosniff`, `X-Frame-Options`, CSP, HSTS. Frontend: `_headers` con CSP que solo permite conectar con la API | `curl -I` |
| 8 | Imágenes huérfanas al editar/borrar | Baja | Se borra la imagen antigua del almacenamiento (solo si es nuestra) | `test_api.py` |
| 9 | Errores 500 con HTML/trazas | Baja | Errores de BD → JSON genérico 503 | — |
| — | Token JWT en `localStorage` | Aceptado | Se mantiene: cookies entre dominios distintos (Pages/Render) exigirían `SameSite=None` + CSRF. La CSP estricta reduce el riesgo de XSS. | — |

Secretos: ningún `.env` está en git (`.gitignore` raíz y por carpeta). Los valores reales de producción
están solo en `2-backend-flask/.env.supabase` (local, permisos `600`, ignorado) y en el panel de Render.
`docker-compose.yml` y `pgadmin/pgpass` contienen solo la contraseña del PostgreSQL **local** de desarrollo.

## 6. Pruebas realizadas

| Prueba | Resultado |
|---|---|
| `tests/test_api.py` contra backend local (docker-compose, `uploads/`) | 36/36 |
| `tests/test_api.py` contra Supabase Postgres + Storage (pooler, rol mínimo, gunicorn, `APP_ENV=production`) | 36/36 |
| Ídem con `TEST_RATE_LIMIT=1` (límite de intentos de login → 429) | 37/37 |
| Tras las pruebas: bucket sin ficheros huérfanos y solo los 15 juegos de ejemplo | OK |
| Acceso anónimo a la API REST y Storage de Supabase | denegado |
| Recorrido E2E Playwright (26 pasos) sobre la build servida con `wrangler pages dev` (cabeceras reales de Cloudflare) | sin errores de CSP |
| Comparación píxel a píxel original vs. modificado (`e2e/comparar.mjs`) | 0 píxeles distintos |
| **Producción**: `tests/test_api.py https://videojuegos-api-4se1.onrender.com` | 36/36 |
| **Producción**: recorrido E2E de 26 pasos en https://videojuegos-portal.pages.dev | OK (imagen en Supabase Storage) |
| **Producción**: comparación píxel a píxel con el original (portada, página completa, login, formulario, móvil) | 0 píxeles distintos |
| **Producción**: CORS solo para `https://videojuegos-portal.pages.dev`; CSP, HSTS, `nosniff`, `X-Frame-Options` | OK |
| **Producción**: asesor de seguridad de Supabase; bucket sin huérfanos; 15 juegos, 1 usuario | sin avisos |

Capturas de cada pantalla y proceso: [`docs/capturas/`](capturas/).

## 7. Cómo repetir las pruebas

```bash
# API contra el entorno que se quiera
cd 2-backend-flask
python tests/test_api.py http://127.0.0.1:5001

# Probar el backend local contra Supabase sin tocar el .env de desarrollo
ENV_FILE=.env.supabase flask --app app init-admin
ENV_FILE=.env.supabase gunicorn app:app --bind 127.0.0.1:5001

# Recorrido visual con capturas (credenciales solo por entorno)
cd e2e && npm install
FRONT_URL=https://videojuegos-portal.pages.dev API_URL=https://videojuegos-api-4se1.onrender.com \
OUT_DIR=../docs/capturas/03-produccion ADMIN_PASSWORD='…' node capturas.mjs
```
