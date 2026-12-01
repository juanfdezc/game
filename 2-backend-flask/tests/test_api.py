"""Test de integración de la API sin depender del frontend.

Requisitos: backend arrancado (python app.py) y PostgreSQL con los datos iniciales.
Uso:  python tests/test_api.py [URL_BASE]      (por defecto http://127.0.0.1:5001)
"""
import io
import os
import sys

import jwt
import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5001").rstrip("/")
USER = os.environ.get("ADMIN_USER", "admin")
PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin1234")

passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  OK    {name}")
    else:
        failed += 1
        print(f"  FALLO {name} {detail}")


def main():
    print("Salud y cabeceras")
    r = requests.get(f"{BASE}/api/health")
    check("GET /api/health -> 200", r.status_code == 200, r.text)
    check("cabecera X-Content-Type-Options: nosniff", r.headers.get("X-Content-Type-Options") == "nosniff")

    print("Listado público")
    r = requests.get(f"{BASE}/api/games")
    check("GET /api/games -> 200 sin autenticación", r.status_code == 200)
    check("hay juegos cargados", len(r.json()) >= 15)
    r = requests.get(f"{BASE}/api/games", params={"q": "zelda"})
    check("búsqueda ?q=zelda filtra", len(r.json()) == 1 and "Zelda" in r.json()[0]["nombre"])
    r = requests.get(f"{BASE}/api/games", params={"orden": "nombre"})
    nombres = [g["nombre"] for g in r.json()]
    check("orden=nombre ordena alfabéticamente", nombres == sorted(nombres))

    print("Autenticación")
    new_game = {"nombre": "Test Game", "descripcion": "d", "anio": 2024, "url": "https://x.com", "imagen": ""}
    check("POST sin token -> 401", requests.post(f"{BASE}/api/games", json=new_game).status_code == 401)
    check("POST con token inválido -> 401",
          requests.post(f"{BASE}/api/games", json=new_game, headers={"Authorization": "Bearer xxx"}).status_code == 401)
    check("login con credenciales malas -> 401",
          requests.post(f"{BASE}/api/auth/login", json={"username": USER, "password": "mal"}).status_code == 401)
    r = requests.post(f"{BASE}/api/auth/login", json={"username": USER, "password": PASSWORD})
    check("login correcto -> 200 con token", r.status_code == 200 and "token" in r.json(), r.text)
    auth = {"Authorization": f"Bearer {r.json()['token']}"}

    print("CRUD")
    r = requests.post(f"{BASE}/api/games", json=new_game, headers=auth)
    check("POST /api/games -> 201", r.status_code == 201, r.text)
    game_id = r.json()["id"]
    check("GET /api/games/<id> devuelve el creado", requests.get(f"{BASE}/api/games/{game_id}").json()["nombre"] == "Test Game")
    check("POST inválido (sin nombre) -> 400",
          requests.post(f"{BASE}/api/games", json={"anio": 2000}, headers=auth).status_code == 400)
    check("POST inválido (anio no numérico) -> 400",
          requests.post(f"{BASE}/api/games", json={"nombre": "x", "anio": "abc"}, headers=auth).status_code == 400)

    r = requests.put(f"{BASE}/api/games/{game_id}", json={"nombre": "Test Game 2", "anio": 2025}, headers=auth)
    check("PUT -> 200 y cambios aplicados", r.status_code == 200 and r.json()["nombre"] == "Test Game 2" and r.json()["anio"] == 2025, r.text)
    check("PUT conserva campos no enviados", r.json()["descripcion"] == "d")
    check("PUT sin token -> 401", requests.put(f"{BASE}/api/games/{game_id}", json={"nombre": "z"}).status_code == 401)
    check("PUT id inexistente -> 404",
          requests.put(f"{BASE}/api/games/999999", json={"nombre": "z"}, headers=auth).status_code == 404)

    print("Subida de imágenes")
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
    r = requests.post(f"{BASE}/api/upload", files={"file": ("a.png", io.BytesIO(png), "image/png")}, headers=auth)
    check("upload PNG -> 201 con url", r.status_code == 201 and "url" in r.json(), r.text)
    img_url = r.json().get("url", "") if r.status_code == 201 else ""
    if img_url:
        check("la imagen subida se sirve", requests.get(img_url).content == png)
    r = requests.post(f"{BASE}/api/upload", files={"file": ("a.exe", io.BytesIO(b"x"))}, headers=auth)
    check("upload extensión no permitida -> 400", r.status_code == 400)
    check("upload sin token -> 401",
          requests.post(f"{BASE}/api/upload", files={"file": ("a.png", io.BytesIO(png))}).status_code == 401)

    print("Seguridad (validación y subida)")
    for campo, valor in (("url", "javascript:alert(1)"), ("imagen", "javascript:alert(1)"),
                         ("imagen", "data:text/html,<script>alert(1)</script>"), ("imagen", "/images/../app.py")):
        r = requests.put(f"{BASE}/api/games/{game_id}", json={campo: valor}, headers=auth)
        check(f"PUT {campo}={valor[:25]!r} -> 400", r.status_code == 400, r.text)
    r = requests.post(f"{BASE}/api/games", json={**new_game, "nombre": "x" * 151}, headers=auth)
    check("POST nombre de 151 caracteres -> 400", r.status_code == 400)
    r = requests.post(f"{BASE}/api/upload", files={"file": ("falsa.png", io.BytesIO(b"<html>no soy png</html>"))}, headers=auth)
    check("upload con extensión .png pero contenido HTML -> 400", r.status_code == 400, r.text)
    sin_exp = jwt.encode({"sub": USER}, "cualquier-cosa", algorithm="HS256")
    check("token firmado con otra clave -> 401",
          requests.post(f"{BASE}/api/games", json=new_game, headers={"Authorization": f"Bearer {sin_exp}"}).status_code == 401)

    print("La imagen se borra del almacenamiento al borrar el juego")
    # Se reutiliza la imagen subida arriba para no dejar ficheros huérfanos en el almacenamiento.
    # Para comprobar el borrado se evita la caché de la CDN (Supabase) con un parámetro único.
    sin_cache = lambda url: requests.get(url, params={"nocache": os.urandom(4).hex()}, headers={"Cache-Control": "no-cache"})
    r = requests.post(f"{BASE}/api/games", json={**new_game, "imagen": img_url}, headers=auth)
    check("POST con la imagen subida -> 201", r.status_code == 201, r.text)
    check("la imagen existe antes de borrar", sin_cache(img_url).status_code == 200)
    requests.delete(f"{BASE}/api/games/{r.json()['id']}", headers=auth)
    check("tras DELETE la imagen ya no existe en el almacenamiento", sin_cache(img_url).status_code in (400, 404))

    print("Borrado")
    check("DELETE sin token -> 401", requests.delete(f"{BASE}/api/games/{game_id}").status_code == 401)
    check("DELETE -> 204", requests.delete(f"{BASE}/api/games/{game_id}", headers=auth).status_code == 204)
    check("GET tras borrar -> 404", requests.get(f"{BASE}/api/games/{game_id}").status_code == 404)
    check("DELETE repetido -> 404", requests.delete(f"{BASE}/api/games/{game_id}", headers=auth).status_code == 404)

    if os.environ.get("TEST_RATE_LIMIT") == "1":
        print("Límite de intentos de login")
        codigos = [requests.post(f"{BASE}/api/auth/login", json={"username": USER, "password": "mal"}).status_code
                   for _ in range(12)]
        check("tras 10 intentos fallidos en un minuto -> 429", 429 in codigos, codigos)

    print(f"\n{passed} correctos, {failed} fallidos")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
