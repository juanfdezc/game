import logging
import os
import re
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

from storage import ALLOWED_EXTENSIONS, crear_storage, detectar_formato

# ENV_FILE permite elegir otro fichero (p. ej. .env.supabase) sin tocar el .env de desarrollo.
# Si se indica, manda sobre lo que el CLI de Flask haya cargado ya de .env.
# (En Render no hay fichero: las variables vienen del panel y load_dotenv no hace nada.)
if os.environ.get("ENV_FILE"):
    load_dotenv(os.environ["ENV_FILE"], override=True)
else:
    load_dotenv()

# ---------- Configuración (todo por variables de entorno) ----------

PRODUCTION = os.environ.get("APP_ENV", "development").lower() == "production"
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://videojuegos:videojuegos@localhost:5434/videojuegos"
)
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret")
JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "8"))
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin1234")
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
MAX_UPLOAD_MB = 5

if PRODUCTION:
    # En producción no se admite ningún valor por defecto inseguro: si falta algo, no arranca.
    problemas = []
    if "DATABASE_URL" not in os.environ:
        problemas.append("DATABASE_URL no definida")
    if len(os.environ.get("JWT_SECRET", "")) < 32:
        problemas.append("JWT_SECRET debe tener al menos 32 caracteres")
    if len(os.environ.get("ADMIN_PASSWORD", "")) < 12 or ADMIN_PASSWORD == "admin1234":
        problemas.append("ADMIN_PASSWORD debe definirse con al menos 12 caracteres")
    if not os.environ.get("CORS_ORIGINS", "").strip():
        problemas.append("CORS_ORIGINS no definida (p. ej. https://<proyecto>.pages.dev)")
    elif any(o == "*" or o.endswith("/") or not o.startswith(("https://", "http://localhost")) for o in CORS_ORIGINS):
        problemas.append("CORS_ORIGINS solo admite orígenes https:// concretos, sin barra final (o localhost)")
    if problemas:
        raise RuntimeError("Configuración de producción inválida: " + "; ".join(problemas))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
logging.basicConfig(level=logging.INFO)

# Detrás de un proxy (Render, nginx...) hay que confiar en X-Forwarded-* para conocer
# la IP real (límite de intentos) y el esquema https (URLs de imágenes locales).
TRUST_PROXY = int(os.environ.get("TRUST_PROXY", "0"))
if TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=TRUST_PROXY, x_proto=TRUST_PROXY, x_host=TRUST_PROXY)

CORS(
    app,
    origins=CORS_ORIGINS,
    methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)

limiter = Limiter(get_remote_address, app=app, storage_uri="memory://", default_limits=[])
storage = crear_storage(UPLOAD_DIR)


@app.after_request
def cabeceras_seguridad(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("Content-Security-Policy", "default-src 'none'; img-src 'self'; frame-ancestors 'none'")
    if PRODUCTION:
        resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    if request.path.startswith("/api/auth"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


# ---------- Base de datos ----------

def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(
            DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor, connect_timeout=10
        )
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False, commit=False):
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall() if cur.description else None
        if commit:
            db.commit()
    if rows is None:
        return None
    return (rows[0] if rows else None) if one else rows


def ensure_admin():
    """Crea el usuario administrador inicial si no existe (idempotente y seguro con varios workers)."""
    with app.app_context():
        query(
            "INSERT INTO usuarios (username, password_hash) VALUES (%s, %s) ON CONFLICT (username) DO NOTHING",
            (ADMIN_USER, generate_password_hash(ADMIN_PASSWORD)),
            commit=True,
        )


@app.cli.command("init-admin")
def init_admin_command():
    """flask --app app init-admin  → crea el admin inicial (se usa al arrancar en Render)."""
    ensure_admin()
    print(f"Usuario administrador '{ADMIN_USER}' listo")


@app.get("/api/health")
def health():
    query("SELECT 1", one=True)
    return jsonify(status="ok")


# ---------- Autenticación (JWT) ----------

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify(error="Falta el token de autenticación"), 401
        try:
            payload = jwt.decode(
                header[7:], JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]}
            )
        except jwt.ExpiredSignatureError:
            return jsonify(error="El token ha caducado"), 401
        except jwt.InvalidTokenError:
            return jsonify(error="Token inválido"), 401
        g.user = payload["sub"]
        return fn(*args, **kwargs)

    return wrapper


@app.post("/api/auth/login")
@limiter.limit(lambda: os.environ.get("LOGIN_RATE_LIMIT", "10 per minute;50 per hour"))
def login():
    data = request.get_json(silent=True) or {}
    username, password = data.get("username", ""), data.get("password", "")
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify(error="Credenciales incorrectas"), 401
    user = query("SELECT * FROM usuarios WHERE username = %s", (username[:50],), one=True)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Credenciales incorrectas"), 401
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": user["username"], "iat": now, "exp": now + timedelta(hours=JWT_EXPIRES_HOURS)},
        JWT_SECRET,
        algorithm="HS256",
    )
    return jsonify(token=token, username=user["username"])


# ---------- Juegos ----------

MAX_LEN = {"nombre": 150, "descripcion": 2000, "url": 500, "imagen": 500}
URL_HTTP = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)
IMAGEN_LOCAL = re.compile(r"^/images/[A-Za-z0-9._-]+$")


def validate_game(data, partial=False):
    """Devuelve (campos_limpios, error)."""
    if not isinstance(data, dict):
        return None, "Se esperaba un objeto JSON"
    clean = {}
    for field in ("nombre", "descripcion", "url", "imagen"):
        if field in data:
            if not isinstance(data[field], str):
                return None, f"'{field}' debe ser texto"
            clean[field] = data[field].strip()
            if len(clean[field]) > MAX_LEN[field]:
                return None, f"'{field}' no puede superar {MAX_LEN[field]} caracteres"
    # Solo enlaces http(s): evita XSS almacenado con "javascript:" o "data:" en href/src
    if clean.get("url") and not URL_HTTP.match(clean["url"]):
        return None, "'url' debe empezar por http:// o https://"
    if clean.get("imagen") and not (URL_HTTP.match(clean["imagen"]) or IMAGEN_LOCAL.match(clean["imagen"])):
        return None, "'imagen' debe ser una URL http(s) o una ruta /images/<fichero>"
    if "anio" in data:
        try:
            clean["anio"] = int(data["anio"])
        except (TypeError, ValueError):
            return None, "'anio' debe ser un entero"
        if not 1950 <= clean["anio"] <= 2100:
            return None, "'anio' debe estar entre 1950 y 2100"
    if not partial:
        for required in ("nombre", "anio"):
            if not clean.get(required):
                return None, f"'{required}' es obligatorio"
    elif "nombre" in clean and not clean["nombre"]:
        return None, "'nombre' no puede estar vacío"
    return clean, None


def borrar_imagen(url):
    """Borra del almacenamiento una imagen subida por nosotros (sin romper la petición si falla)."""
    try:
        storage.borrar(url, request.host_url)
    except Exception:  # noqa: BLE001 - limpieza best-effort
        app.logger.warning("No se pudo borrar la imagen antigua", exc_info=True)


@app.get("/api/games")
def list_games():
    q = request.args.get("q", "").strip()[:100]
    order = {
        "recientes": "anio DESC, id",
        "antiguos": "anio ASC, id",
        "nombre": "nombre ASC",
    }.get(request.args.get("orden", "recientes"), "anio DESC, id")
    sql = "SELECT * FROM juegos"
    params = ()
    if q:
        sql += " WHERE nombre ILIKE %s OR descripcion ILIKE %s"
        params = (f"%{q}%", f"%{q}%")
    return jsonify(query(f"{sql} ORDER BY {order}", params))


@app.get("/api/games/<int:game_id>")
def get_game(game_id):
    game = query("SELECT * FROM juegos WHERE id = %s", (game_id,), one=True)
    if not game:
        return jsonify(error="Juego no encontrado"), 404
    return jsonify(game)


@app.post("/api/games")
@require_auth
def create_game():
    clean, error = validate_game(request.get_json(silent=True))
    if error:
        return jsonify(error=error), 400
    game = query(
        """INSERT INTO juegos (nombre, descripcion, anio, url, imagen)
           VALUES (%(nombre)s, %(descripcion)s, %(anio)s, %(url)s, %(imagen)s) RETURNING *""",
        {"descripcion": "", "url": "", "imagen": "", **clean},
        one=True,
        commit=True,
    )
    return jsonify(game), 201


@app.put("/api/games/<int:game_id>")
@require_auth
def update_game(game_id):
    clean, error = validate_game(request.get_json(silent=True), partial=True)
    if error:
        return jsonify(error=error), 400
    if not clean:
        return jsonify(error="No hay campos que actualizar"), 400
    anterior = query("SELECT imagen FROM juegos WHERE id = %s", (game_id,), one=True)
    # Los nombres de columna salen de la lista blanca de validate_game, no del cliente
    sets = ", ".join(f"{col} = %({col})s" for col in clean)
    game = query(
        f"UPDATE juegos SET {sets} WHERE id = %(id)s RETURNING *",
        {**clean, "id": game_id},
        one=True,
        commit=True,
    )
    if not game:
        return jsonify(error="Juego no encontrado"), 404
    if anterior and anterior["imagen"] != game["imagen"]:
        borrar_imagen(anterior["imagen"])
    return jsonify(game)


@app.delete("/api/games/<int:game_id>")
@require_auth
def delete_game(game_id):
    game = query("DELETE FROM juegos WHERE id = %s RETURNING id, imagen", (game_id,), one=True, commit=True)
    if not game:
        return jsonify(error="Juego no encontrado"), 404
    borrar_imagen(game["imagen"])
    return "", 204


# ---------- Subida de imágenes ----------

@app.post("/api/upload")
@require_auth
@limiter.limit("30 per minute")
def upload_image():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="Falta el fichero 'file'"), 400
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify(error=f"Extensión no permitida (usa {', '.join(sorted(ALLOWED_EXTENSIONS))})"), 400
    datos = file.read()
    fmt = detectar_formato(datos[:16])  # el contenido real manda, no la extensión ni el Content-Type
    if not fmt:
        return jsonify(error="El fichero no es una imagen PNG, JPEG, GIF o WebP válida"), 400
    try:
        url = storage.guardar(datos, fmt, request.host_url)
    except Exception:  # noqa: BLE001
        app.logger.exception("Error guardando la imagen")
        return jsonify(error="No se pudo guardar la imagen"), 502
    return jsonify(url=url), 201


@app.get("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename)


# ---------- Errores en JSON (sin filtrar detalles internos) ----------

@app.errorhandler(413)
def too_large(_e):
    return jsonify(error=f"Fichero demasiado grande (máx. {MAX_UPLOAD_MB} MB)"), 413


@app.errorhandler(429)
def too_many(_e):
    return jsonify(error="Demasiados intentos. Espera un momento y vuelve a probar."), 429


@app.errorhandler(psycopg2.Error)
def db_error(_e):
    app.logger.exception("Error de base de datos")
    return jsonify(error="Error de base de datos"), 503


if __name__ == "__main__":
    ensure_admin()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5001")), debug=not PRODUCTION)
