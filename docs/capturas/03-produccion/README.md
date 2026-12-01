# Capturas — https://videojuegos-portal.pages.dev

Generadas con `e2e/capturas.mjs` el 2026-12-01T11:34:46.132Z.

| # | Fichero | Paso |
|---|---|---|
| 1 | `01-backend-health.png` | Backend operativo: `GET https://videojuegos-api-4se1.onrender.com/api/health` |
| 2 | `02-portada.png` | Portada: cabecera, estadísticas y buscador (sin sesión) |
| 3 | `03-catalogo-completo.png` | Página completa: catálogo, Memory y keywords |
| 4 | `04-busqueda-zelda.png` | Búsqueda por texto ("zelda") filtrando en cliente |
| 5 | `05-busqueda-sin-resultados.png` | Búsqueda sin resultados |
| 6 | `06-orden-nombre.png` | Orden alfabético (A-Z) |
| 7 | `07-orden-antiguos.png` | Orden por año: más antiguos primero |
| 8 | `08-memory-inicio.png` | Minijuego Memory al inicio |
| 9 | `09-memory-jugada.png` | Memory tras voltear dos cartas |
| 10 | `10-keywords.png` | Keywords generadas automáticamente a partir del catálogo |
| 11 | `11-login-modal.png` | Modal de inicio de sesión |
| 12 | `12-login-error.png` | Login con contraseña errónea → "Credenciales incorrectas" |
| 13 | `13-sesion-iniciada.png` | Sesión iniciada: aparecen Añadir / Editar / Eliminar |
| 14 | `14-form-anadir-vacio.png` | Formulario "Añadir videojuego" vacío |
| 15 | `15-form-anadir-relleno.png` | Formulario relleno con imagen subida desde el ordenador |
| 16 | `16-juego-creado.png` | Juego creado: aparece en el catálogo con la imagen subida |
| 17 | `17-imagen-almacenada.png` | La imagen se sirve desde el almacenamiento: `iiejlgeiscnqoxdalyqx.supabase.co` |
| 18 | `18-api-juego-creado.png` | JSON del juego en la API (columna `imagen` con la URL persistente) |
| 19 | `19-form-editar.png` | Formulario de edición con los datos actuales |
| 20 | `20-juego-editado.png` | Juego editado: el año cambia a 2020 |
| 21 | `21-validacion-url-peligrosa.png` | El backend rechaza un enlace `javascript:` (protección XSS) |
| 22 | `22-eliminar-confirmacion.png` | Confirmación de borrado dentro de la tarjeta |
| 23 | `23-juego-eliminado.png` | Juego eliminado: ya no aparece en la búsqueda |
| 24 | `24-recarga-persistencia.png` | Tras recargar (F5) la sesión y los datos persisten |
| 25 | `25-sesion-cerrada.png` | Sesión cerrada: desaparecen los botones de administración |
| 26 | `26-movil.png` | Vista móvil (390 px) |

Errores de consola: 

```
Failed to load resource: the server responded with a status of 401 ()
Failed to load resource: the server responded with a status of 400 ()
```
