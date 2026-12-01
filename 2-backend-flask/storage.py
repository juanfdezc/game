"""Almacenamiento de las imágenes subidas.

Dos implementaciones con la misma interfaz, elegidas con STORAGE_BACKEND:

* ``local`` (por defecto): disco del servidor (carpeta ``uploads/``), servido por Flask
  en ``/uploads/<nombre>``. Es el comportamiento original (docker-compose / máquina virtual).
* ``supabase``: bucket público de Supabase Storage. Necesario en Render (plan gratuito),
  cuyo disco es efímero y se borra en cada despliegue o reinicio.

La clave secreta de Supabase solo vive en el backend (variable de entorno); el navegador
nunca la ve: sube el fichero al backend y este lo reenvía al bucket.
"""
import os
import uuid
from urllib.parse import quote

import requests

# Firmas ("magic bytes") de los formatos admitidos: no basta con fiarse de la extensión.
_FIRMAS = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "gif": (b"GIF87a", b"GIF89a"),
}
MIME = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def detectar_formato(cabecera: bytes):
    """Devuelve 'png' | 'jpg' | 'gif' | 'webp' según el contenido real, o None."""
    if cabecera[:4] == b"RIFF" and cabecera[8:12] == b"WEBP":
        return "webp"
    for fmt, firmas in _FIRMAS.items():
        if any(cabecera.startswith(f) for f in firmas):
            return fmt
    return None


class LocalStorage:
    def __init__(self, upload_dir):
        self.upload_dir = upload_dir
        os.makedirs(upload_dir, exist_ok=True)

    def guardar(self, datos: bytes, fmt: str, base_url: str) -> str:
        nombre = f"{uuid.uuid4().hex}.{fmt}"  # nombre generado: evita colisiones y path traversal
        with open(os.path.join(self.upload_dir, nombre), "wb") as f:
            f.write(datos)
        return f"{base_url.rstrip('/')}/uploads/{nombre}"

    def borrar(self, url: str, base_url: str) -> None:
        prefijo = f"{base_url.rstrip('/')}/uploads/"
        if not url.startswith(prefijo):
            return  # no es una imagen nuestra (URL externa o /images/...)
        nombre = os.path.basename(url[len(prefijo):])
        ruta = os.path.join(self.upload_dir, nombre)
        if nombre and os.path.isfile(ruta):
            os.remove(ruta)


class SupabaseStorage:
    def __init__(self, url, secret_key, bucket):
        self.api = f"{url.rstrip('/')}/storage/v1/object"
        self.public_prefix = f"{self.api}/public/{bucket}/"
        self.bucket = bucket
        self.headers = {"apikey": secret_key, "Authorization": f"Bearer {secret_key}"}

    def guardar(self, datos: bytes, fmt: str, base_url: str = "") -> str:
        nombre = f"juegos/{uuid.uuid4().hex}.{fmt}"
        r = requests.post(
            f"{self.api}/{self.bucket}/{nombre}",
            data=datos,
            headers={**self.headers, "Content-Type": MIME[fmt], "x-upsert": "false",
                     "Cache-Control": "max-age=31536000"},
            timeout=30,
        )
        if r.status_code >= 300:
            raise RuntimeError(f"Supabase Storage respondió {r.status_code}")
        return self.public_prefix + quote(nombre)

    def borrar(self, url: str, base_url: str = "") -> None:
        if not url.startswith(self.public_prefix):
            return
        nombre = url[len(self.public_prefix):]
        if ".." in nombre:
            return
        requests.delete(f"{self.api}/{self.bucket}/{nombre}", headers=self.headers, timeout=15)


def crear_storage(upload_dir):
    backend = os.environ.get("STORAGE_BACKEND", "local").lower()
    if backend == "supabase":
        faltan = [v for v in ("SUPABASE_URL", "SUPABASE_SECRET_KEY") if not os.environ.get(v)]
        if faltan:
            raise RuntimeError(f"STORAGE_BACKEND=supabase requiere: {', '.join(faltan)}")
        return SupabaseStorage(
            os.environ["SUPABASE_URL"],
            os.environ["SUPABASE_SECRET_KEY"],
            os.environ.get("SUPABASE_BUCKET", "juegos-imagenes"),
        )
    if backend != "local":
        raise RuntimeError("STORAGE_BACKEND debe ser 'local' o 'supabase'")
    return LocalStorage(upload_dir)
