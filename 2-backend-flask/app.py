import os
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://videojuegos:videojuegos@localhost:5434/videojuegos"
)
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret")
JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "8"))
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB por subida
CORS(app, origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","))


# ---------- Base de datos ----------

def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)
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
    """Crea el usuario administrador inicial si no existe."""
    username = os.environ.get("ADMIN_USER", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "admin1234")
    with app.app_context():
        if not query("SELECT 1 FROM usuarios WHERE username = %s", (username,), one=True):
            query(
                "INSERT INTO usuarios (username, password_hash) VALUES (%s, %s)",
                (username, generate_password_hash(password)),
                commit=True,
            )


# ---------- Autenticación (JWT) ----------

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify(error="Falta el token de autenticación"), 401
        try:
            payload = jwt.decode(header[7:], JWT_SECRET, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify(error="El token ha caducado"), 401
        except jwt.InvalidTokenError:
            return jsonify(error="Token inválido"), 401
        g.user = payload["sub"]
        return fn(*args, **kwargs)

    return wrapper


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    user = query(
        "SELECT * FROM usuarios WHERE username = %s", (data.get("username", ""),), one=True
    )
    if not user or not check_password_hash(user["password_hash"], data.get("password", "")):
        return jsonify(error="Credenciales incorrectas"), 401
    token = jwt.encode(
        {
            "sub": user["username"],
            "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRES_HOURS),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    return jsonify(token=token, username=user["username"])


# ---------- Juegos ----------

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


@app.get("/api/games")
def list_games():
    q = request.args.get("q", "").strip()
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
    return jsonify(game)


@app.delete("/api/games/<int:game_id>")
@require_auth
def delete_game(game_id):
    game = query("DELETE FROM juegos WHERE id = %s RETURNING id", (game_id,), one=True, commit=True)
    if not game:
        return jsonify(error="Juego no encontrado"), 404
    return "", 204


# ---------- Subida de imágenes ----------

@app.post("/api/upload")
@require_auth
def upload_image():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="Falta el fichero 'file'"), 400
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify(error=f"Extensión no permitida (usa {', '.join(sorted(ALLOWED_EXTENSIONS))})"), 400
    name = f"{uuid.uuid4().hex}.{ext}"  # nombre generado: evita colisiones y path traversal
    file.save(os.path.join(UPLOAD_DIR, name))
    return jsonify(url=f"{request.host_url.rstrip('/')}/uploads/{name}"), 201


@app.get("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.errorhandler(413)
def too_large(_e):
    return jsonify(error="Fichero demasiado grande (máx. 5 MB)"), 413


if __name__ == "__main__":
    ensure_admin()
    app.run(host="127.0.0.1", port=5001, debug=True)
