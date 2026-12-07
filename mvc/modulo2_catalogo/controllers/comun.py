from __future__ import annotations

import hmac
import html
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Any

try:
    from typing import Never
except ImportError:  # Python < 3.11
    from typing_extensions import Never

import web
from mvc.compartido.fotos_publicas import foto_url
from mvc.compartido.archivos import vacuna_url
from mvc.compartido.interfaz import navegacion

from mvc.compartido.seguridad import verificar
from mvc.compartido.sesion import Usuario, consultar_sesion

logger = logging.getLogger(__name__)

RAIZ_PROYECTO = Path(__file__).resolve().parents[3]
CARPETA_FOTOS = RAIZ_PROYECTO / "static" / "fotos" / "mascotas"
EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
TAMANO_MAXIMO_BYTES = 5 * 1024 * 1024  # 5 MB


def csrf_sesion() -> str:
    try:
        if getattr(web.ctx, "session", None) is not None:
            return csrf()
    except Exception:
        return ""
    return ""


def rol_usuario(valor: Any) -> str:
    if isinstance(valor, dict):
        return str(valor.get("rol", ""))
    texto = html.unescape(str(valor or ""))
    for rol in ("Adoptante", "Publicador", "Admin"):
        if f"'{rol}'" in texto or f'"{rol}"' in texto:
            return rol
    return ""


render = web.template.render(
    str(Path(__file__).resolve().parents[1] / "views"),
    base="base",
    globals={"vacuna_url": vacuna_url, "foto_url": foto_url, "navegacion": navegacion, "csrf_sesion": csrf_sesion, "rol_usuario": rol_usuario},
)


def validar_enlace(valor: str) -> int:
    identificador = verificar(valor)
    if identificador is None:
        denegar()
    return identificador


def denegar() -> Never:
    raise web.notfound("Recurso no encontrado o acceso denegado")


def error_formulario(mensaje: str) -> Never:
    raise web.HTTPError("400 Bad Request", {"Content-Type": "text/plain; charset=utf-8"}, mensaje)


def csrf() -> str:
    sesion = web.ctx.session
    if not sesion.get("csrf"):
        sesion.csrf = secrets.token_hex(32)
    return sesion.csrf


def validar_csrf(datos: Any) -> None:
    recibido = str(datos.get("csrf", ""))
    esperado = str(web.ctx.session.get("csrf", ""))
    if not esperado or not hmac.compare_digest(esperado.encode(), recibido.encode()):
        raise web.forbidden("El formulario caducó. Recarga la página.")


def obtener_usuario_opcional() -> Usuario | None:
    return consultar_sesion()


def guardar_foto_mascota(archivo_input: Any) -> str | None:
    """Valida extensión (.jpg, .jpeg, .png, .webp), guarda con timestamp y devuelve el nombre."""
    if archivo_input is None or not getattr(archivo_input, "filename", ""):
        return None

    from mvc.compartido.archivos import guardar_imagen
    try:
        nombre = guardar_imagen(archivo_input, CARPETA_FOTOS)
        from mvc.compartido.fotos_publicas import compartir_foto
        try:
            compartir_foto(nombre, CARPETA_FOTOS / nombre)
        except Exception:
            (CARPETA_FOTOS / nombre).unlink(missing_ok=True)
            error_formulario("No se pudo compartir la fotografía. Revisa la conexión y el almacenamiento de Supabase.")
        return nombre
    except ValueError as error:
        error_formulario(str(error))


def eliminar_foto_fisica(nombre_archivo: str) -> None:
    """Elimina la foto anterior del disco al actualizar (RNT04)."""
    if not nombre_archivo or nombre_archivo == "mascota_default.webp":
        return
    ruta = CARPETA_FOTOS / os.path.basename(nombre_archivo)
    try:
        if ruta.exists() and ruta.is_file():
            os.remove(ruta)
    except Exception as error:
        logger.warning("Error 29 al eliminar foto anterior %s: %s", nombre_archivo, error)