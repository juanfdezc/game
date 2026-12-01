# Práctica 1C — Consumo de APIs y backend propio

## Entrega — para el profesor

### Cómo entrar

| | |
|---|---|
| **Web (frontend)** | **https://videojuegos-portal.pages.dev** |
| API (backend) | https://videojuegos-api-4se1.onrender.com/api/games · salud: [`/api/health`](https://videojuegos-api-4se1.onrender.com/api/health) |
| Usuario administrador | `admin` — **la contraseña se entrega aparte** (comentario de la entrega); no está en el repositorio |

- Sin iniciar sesión se puede ver el catálogo, buscar, ordenar, ver las keywords y jugar al Memory.
- Con **Iniciar sesión (administrar)** aparecen **Añadir juego**, **Editar** y **Eliminar**; al añadir se puede subir una imagen desde el ordenador.
- ⏱️ El backend usa el plan gratuito de Render: si lleva 15 min sin uso, **la primera carga tarda ~30-60 s**
  (la web muestra *"El servidor se está despertando…"*). Después va a velocidad normal.

### Qué se ha hecho (resumen del proceso)

La aplicación (Vue 3 + Vite, Flask, PostgreSQL) funcionaba en local con Docker Compose y en una máquina
virtual de Google Cloud. Se ha preparado una **arquitectura alternativa con planes gratuitos**:

```
Cloudflare Pages (frontend)  ──►  Render (backend Flask)  ──►  Supabase (PostgreSQL + imágenes)
```

1. **Análisis y referencia visual** — se recorrió la app original con Playwright y se guardaron capturas de cada
   pantalla: [`docs/capturas/00-original-local/`](docs/capturas/00-original-local/).
2. **Revisión de seguridad** — se encontraron y corrigieron, entre otros, un **XSS almacenado**
   (se podía guardar un enlace `javascript:` — [antes](docs/capturas/00-original-local/21-VULNERABLE-url-javascript.png) /
   [después](docs/capturas/03-produccion/21-validacion-url-peligrosa.png)), credenciales por defecto en producción,
   login sin límite de intentos, subidas validadas solo por extensión y tablas expuestas por la API pública de Supabase.
3. **Backend preparado para la nube** — configuración por variables de entorno, imágenes en Supabase Storage
   (el disco de Render se borra en cada despliegue), `gunicorn`, `/api/health`, CORS restringido y cabeceras de seguridad.
   Sigue funcionando igual en local con Docker Compose.
4. **Supabase** — esquema + los 15 juegos de ejemplo, RLS, usuario de base de datos con permisos mínimos y bucket de imágenes
   ([`sql/supabase/03_seguridad.sql`](2-backend-flask/sql/supabase/03_seguridad.sql)).
5. **Pruebas antes de subir** — 36 pruebas automáticas de la API ([`tests/test_api.py`](2-backend-flask/tests/test_api.py))
   en local, contra Supabase y en producción; recorrido de 26 pasos con Playwright en cada entorno; y comparación
   píxel a píxel con el original: **diseño idéntico (0 píxeles distintos)**.
6. **Despliegue** — Render (backend, [`render.yaml`](render.yaml)) y Cloudflare Pages (frontend), ambos conectados a
   GitHub: cada `git push` a `main` vuelve a desplegar.

📄 Detalle completo (pasos, variables de entorno, seguridad, límites gratuitos, pruebas):
**[`docs/DESPLIEGUE-CLOUD.md`](docs/DESPLIEGUE-CLOUD.md)**
📸 Capturas de cada pantalla y proceso: **[`docs/capturas/`](docs/capturas/)** — en producción:
[portada](docs/capturas/03-produccion/02-portada.png) ·
[sesión iniciada](docs/capturas/03-produccion/13-sesion-iniciada.png) ·
[juego creado con imagen](docs/capturas/03-produccion/16-juego-creado.png) ·
[imagen en Supabase](docs/capturas/03-produccion/17-imagen-almacenada.png) ·
[móvil](docs/capturas/03-produccion/26-movil.png)

---


```
1-usuarios-api/      Ej. 1: Vue 3 + Axios contra https://dummyjson.com/users
2-backend-flask/     Ej. 2: API REST en Flask + PostgreSQL (docker-compose, SQL inicial, tests)
3-frontend-juegos/   Ej. 3: app de videojuegos de la P1B consumiendo el backend del ej. 2
vite-project/        App original de la P1B (sin tocar, solo referencia)
e2e/                 Recorrido visual con Playwright (capturas) y comparador de capturas
docs/                Guía de despliegue en la nube y capturas de cada pantalla/proceso
render.yaml          Blueprint de Render (backend, plan gratuito)
```

> **Despliegue alternativo en la nube (gratuito):** frontend en **Cloudflare Pages**, backend en **Render**
> y PostgreSQL + imágenes en **Supabase**. Pasos, variables de entorno, revisión de seguridad y pruebas en
> [`docs/DESPLIEGUE-CLOUD.md`](docs/DESPLIEGUE-CLOUD.md). Capturas en [`docs/capturas/`](docs/capturas/).

Requisitos: Node ≥ 20.19 (o ≥ 22.12), Python ≥ 3.10, Docker Desktop abierto (PostgreSQL y pgAdmin corren en contenedores).
Puertos usados: 5434 (PostgreSQL), 5050 (pgAdmin), 5001 (API), 5173 (frontend).

## Ejercicio 1 — Usuarios con DummyJSON

```bash
cd 1-usuarios-api
npm install
npm run dev
```

- Lista paginada (10 por página) y búsqueda por nombre vía `GET /users` y `GET /users/search`.
- Formulario de alta vía `POST /users/add`. DummyJSON **simula** la creación (no persiste), por eso los usuarios creados se muestran en un recuadro local de la sesión.
- Axios está configurado una sola vez en `src/api.js` (`baseURL`, `timeout`).

## Ejercicio 2 — Backend Flask + PostgreSQL

### 1. Desplegar PostgreSQL y cargar los datos iniciales

```bash
cd 2-backend-flask
docker compose up -d
```

`docker-compose.yml` levanta `postgres:16-alpine` (usuario/clave/BD: `videojuegos`) en el **puerto 5434** del host y monta `./sql` en `/docker-entrypoint-initdb.d`. En el primer arranque PostgreSQL ejecuta automáticamente:

1. `sql/01_schema.sql` — crea las tablas `usuarios` y `juegos`.
2. `sql/02_seed.sql` — inserta los 15 juegos de la P1B.

Para reiniciar la BD desde cero: `docker compose down -v && docker compose up -d`.
(Si se usa un PostgreSQL propio: crear la BD y ejecutar `psql <url> -f sql/01_schema.sql -f sql/02_seed.sql`, y ajustar `DATABASE_URL`.)

**¿Por qué Docker?** Con un solo comando se obtiene un PostgreSQL con la misma versión, usuario, contraseña y datos iniciales en cualquier máquina, sin instalarlo en el sistema ni tocar otros PostgreSQL que ya existan (por eso el puerto 5434). Los datos viven en el volumen `pgdata`, así que sobreviven a reinicios, y `down -v` deja todo como recién instalado.

### Ver los datos con pgAdmin

El mismo `docker compose up -d` levanta **pgAdmin 4** en <http://localhost:5050> (sin login). El servidor *videojuegos (docker)* ya aparece registrado (`pgadmin/servers.json`); la contraseña se lee de `pgadmin/pgpass` (si la pide, es `videojuegos`). Las tablas están en *Databases → videojuegos → Schemas → public → Tables*; clic derecho en `juegos` → *View/Edit Data → All Rows*.

Con un pgAdmin de escritorio, registrar un servidor con host `localhost`, puerto `5434`, usuario/clave/BD `videojuegos`.

### 2. Arrancar la API

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # ya existe un .env de desarrollo
python app.py               # http://127.0.0.1:5001
```

En Windows: `python -m venv .venv`, `.venv\Scripts\activate` y `copy .env.example .env`.

Se usa el puerto 5001 porque en macOS el 5000 lo ocupa AirPlay. Al arrancar se crea el usuario administrador (`admin` / `admin1234`, configurable en `.env`).

### 3. Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/auth/login` | no | `{username, password}` → `{token}` |
| GET | `/api/games?q=&orden=` | **no** | Lista (`orden`: `recientes`, `antiguos`, `nombre`) |
| GET | `/api/games/<id>` | no | Detalle |
| POST | `/api/games` | sí | Crear (`nombre` y `anio` obligatorios) |
| PUT | `/api/games/<id>` | sí | Editar (campos parciales) |
| DELETE | `/api/games/<id>` | sí | Eliminar |
| POST | `/api/upload` | sí | Subir imagen (multipart, campo `file`) → `{url}` |
| GET | `/api/health` | no | Estado del backend y de la conexión a la BD |

### 4. Tests (sin frontend)

Con el backend arrancado:

```bash
python tests/test_api.py            # o: python tests/test_api.py http://127.0.0.1:5001
```

Comprueba salud y cabeceras, listado público, búsqueda/orden, login, rechazo sin token o con token inválido, CRUD completo, validaciones (400/404), protección XSS (`javascript:`/`data:`), subida de imágenes (contenido real, no solo extensión), borrado de la imagen al borrar el juego y borrado. Con `TEST_RATE_LIMIT=1` comprueba también el límite de intentos de login (429).

## Ejercicio 3 — Frontend conectado al backend

Con PostgreSQL y el backend en marcha:

```bash
cd 3-frontend-juegos
npm install
npm run dev                 # http://localhost:5173
```

- La URL de la API se define en `.env` (`VITE_API_URL`, por defecto `http://127.0.0.1:5001`).
- El catálogo se carga de `GET /api/games` (ya no hay `src/data/games.js`). El buscador, el orden, las palabras clave y el Memory siguen funcionando sobre esos datos.
- Cualquiera puede ver el catálogo. Pulsando **Iniciar sesión** aparecen los botones **Añadir juego**, **Editar** y **Eliminar**; cada operación llama al backend y luego recarga la lista desde la BD.
- El backend solo admite peticiones CORS desde `http://localhost:5173` (variable `CORS_ORIGINS`). Si Vite usa otro puerto, añádelo ahí.

### Comprobación manual de extremo a extremo

1. Sin sesión: se ve el catálogo, pero no aparecen los botones de añadir/editar/eliminar.
2. **Iniciar sesión** con una contraseña errónea → aparece *Credenciales incorrectas*. Con `admin` / `admin1234` → aparece el nombre del usuario y los botones.
3. **Añadir juego** con una imagen subida desde el ordenador → aparece en la lista. En pgAdmin, refrescar `juegos`: hay una fila nueva y su `imagen` apunta a `http://127.0.0.1:5001/uploads/...`.
4. **Editar** el juego (p. ej. el año) → el cambio se ve en la web y en pgAdmin.
5. **Eliminar** → desaparece de la web y de la tabla.
6. Recargar la página (F5): todo sigue igual, porque los datos vienen de PostgreSQL y no de un fichero estático.
7. **Cerrar sesión** → los botones vuelven a ocultarse.

## Mecanismo de autenticación

**JWT (Bearer token)** firmado con HS256:

1. Los usuarios están en la tabla `usuarios`, con la contraseña guardada como hash (`werkzeug.security`, PBKDF2/scrypt), nunca en claro.
2. `POST /api/auth/login` verifica usuario y contraseña y devuelve un token con `sub` (usuario) y `exp` (8 h por defecto).
3. El cliente lo envía en `Authorization: Bearer <token>`. El decorador `@require_auth` valida firma y caducidad y responde `401` si falta, es inválido o ha caducado.
4. Solo `GET /api/games` y `GET /api/games/<id>` son públicos; crear, editar, borrar y subir imágenes exigen token.
5. En el frontend el token se guarda en `localStorage` y un interceptor de Axios lo añade a cada petición. Si el backend responde 401 al borrar, se cierra la sesión.

Se eligió JWT porque es *stateless* y encaja bien con una SPA que habla con una API separada. Limitaciones asumidas para la práctica: no hay registro de usuarios ni roles (un único admin sembrado), y `localStorage` es accesible a scripts de la página (mitigado con una CSP estricta en Cloudflare).

Con `APP_ENV=production` el backend no arranca si `JWT_SECRET` (≥ 32 caracteres) o `ADMIN_PASSWORD` (≥ 12) no están definidos con valores seguros. El login está limitado a 10 intentos/minuto por IP.

## Solución para subir imágenes

**Implementada** (opción 1) y alternativas valoradas:

1. **Subida al propio backend (implementado).** El formulario de juego tiene un `<input type="file">`; el frontend lo envía como `multipart/form-data` a `POST /api/upload` (requiere token). Flask valida la extensión (png/jpg/jpeg/gif/webp), limita el tamaño a 5 MB, lo guarda en `uploads/` con nombre aleatorio (UUID, evitando colisiones y *path traversal*) y devuelve su URL pública (`/uploads/<nombre>`), que se guarda en la columna `imagen` del juego. También se puede pegar una URL externa o una ruta como `/images/x.jpg`.
2. **Almacenamiento de objetos (S3, Cloudinary, Supabase Storage…).** Es la opción para producción: el disco del servidor no escala ni sobrevive a redespliegues. El backend puede generar una *URL prefirmada* y el navegador sube directamente al bucket; en la BD solo se guarda la URL.
3. **Guardar la imagen en PostgreSQL** (`bytea`/base64). Sencillo y transaccional, pero infla la BD y las copias de seguridad, y se sirve peor con caché; solo para imágenes muy pequeñas.

En la nube se usa la **opción 2** (Supabase Storage), porque el disco de Render es efímero: `STORAGE_BACKEND=supabase` (ver `2-backend-flask/storage.py`). En ambos modos se valida el contenido real del fichero (firma PNG/JPEG/GIF/WebP) y se borra la imagen antigua al editar o eliminar un juego. Pendiente: redimensionar/miniaturas.
