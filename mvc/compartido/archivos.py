import io
import logging
import os
import re
import secrets
import warnings
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError
import web

logger = logging.getLogger(__name__)
RAIZ = Path(__file__).resolve().parents[2]
PRIVADAS = RAIZ / "datos_privados" / "hogares"
VACUNAS = RAIZ / "static" / "fotos" / "vacunas"
CHAT = RAIZ / "datos_privados" / "chat"   # fotos tomadas al momento en el chat
MAXIMO = 5 * 1024 * 1024


def bucket_carpeta(carpeta):
    if carpeta == PRIVADAS:
        return "hogares-privados"
    if carpeta == VACUNAS:
        return "vacunas-publicas"
    if carpeta == CHAT:
        return "seguimientos-privados"
    return None


def vacuna_url(nombre):
    from mvc.compartido.conexion import obtener_cliente
    return obtener_cliente().storage.from_("vacunas-publicas").get_public_url(Path(str(nombre)).name)



def guardar_imagen(archivo: Any, carpeta: Path) -> str:
    if not getattr(archivo, "filename", ""):
        raise ValueError("Selecciona una fotografía JPG, PNG o WebP de máximo 5 MB.")
    contenido = archivo.file.read(MAXIMO + 1)
    if not contenido or len(contenido) > MAXIMO:
        raise ValueError("Cada fotografía debe pesar entre 1 byte y 5 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contenido)) as imagen:
                if imagen.format not in ("JPEG", "PNG", "WEBP") or imagen.width * imagen.height > 20000000:
                    raise ValueError("Utiliza una imagen JPG, PNG o WebP de máximo 20 megapíxeles.")
                imagen.load()
                limpia = ImageOps.exif_transpose(imagen).convert("RGB")
                limpia.thumbnail((2000, 2000))
                salida = io.BytesIO()
                limpia.save(salida, format="JPEG", quality=88)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError("El archivo no contiene una fotografía válida.") from None
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = secrets.token_hex(24) + ".jpg"
    descriptor = os.open(carpeta / nombre, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600 if carpeta in (PRIVADAS, CHAT) else 0o644)
    with os.fdopen(descriptor, "wb") as destino:
        destino.write(salida.getvalue())
    bucket = bucket_carpeta(carpeta)
    if bucket:
        try:
            from mvc.compartido.conexion import obtener_cliente
            obtener_cliente().storage.from_(bucket).upload(nombre, salida.getvalue(), {"content-type": "image/jpeg"})
        except Exception:
            (carpeta / nombre).unlink(missing_ok=True)
            logger.error("No se pudo guardar la fotografía en almacenamiento compartido.")
            raise ValueError("No se pudo guardar la foto. Intenta de nuevo o revisa la configuración del almacenamiento.") from None
    return nombre


def leer_privada(nombre: str, carpeta: Path) -> bytes:
    """Devuelve una foto privada desde el disco o, si no está, desde el almacenamiento."""
    if not re.fullmatch(r"[a-f0-9]{48}\.jpg", nombre or ""):
        raise web.notfound()
    if (carpeta / nombre).is_file():
        return (carpeta / nombre).read_bytes()
    try:
        from mvc.compartido.conexion import obtener_cliente
        return obtener_cliente().storage.from_(bucket_carpeta(carpeta)).download(nombre)
    except Exception:
        raise web.notfound() from None


def borrar_imagen(nombre: str, carpeta: Path) -> None:
    if re.fullmatch(r"[a-f0-9]{48}\.jpg", nombre):
        (carpeta / nombre).unlink(missing_ok=True)


class EvidenciaHogar:
    def GET(self, enlace: str, indice: str) -> bytes:
        from mvc.modulo3_solicitudes.controllers.comun import validar_enlace
        from mvc.modulo3_solicitudes.models.solicitudes import detalle
        from mvc.compartido.sesion import validar_sesion
        identificador = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador"])
        fila = detalle(usuario, identificador)
        fotos = (fila.get("evaluacion_hogar") or {}).get("fotos", [])
        if not indice.isdigit() or int(indice) >= len(fotos):
            raise web.notfound()
        nombre = fotos[int(indice)]["archivo"]
        if not re.fullmatch(r"[a-f0-9]{48}\.jpg", nombre):
            raise web.notfound()
        web.header("Content-Type", "image/jpeg")
        web.header("Cache-Control", "private, no-store")
        web.header("X-Content-Type-Options", "nosniff")
        web.header("Referrer-Policy", "no-referrer")
        if (PRIVADAS / nombre).is_file():
            return (PRIVADAS / nombre).read_bytes()
        try:
            from mvc.compartido.conexion import obtener_cliente
            return obtener_cliente().storage.from_("hogares-privados").download(nombre)
        except Exception:
            raise web.notfound() from None
