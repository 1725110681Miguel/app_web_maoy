import hmac
import html
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Any, Never

import web

from mvc.compartido.conexion import obtener_cliente
from mvc.compartido.seguridad import verificar
from mvc.compartido.sesion import Usuario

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
    globals={"csrf_sesion": csrf_sesion, "rol_usuario": rol_usuario},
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
    token = web.ctx.session.get("token")
    if not token:
        return None
    try:
        cliente = obtener_cliente()
        cuenta = cliente.auth.get_user(token)
        filas = (
            cliente.table("sesiones_abiertas")
            .select("usuarios!inner(id_usuario,rol,correo,estado_cuenta)")
            .eq("token", token)
            .limit(1)
            .execute()
            .data
        )
        if filas and cuenta and cuenta.user and cuenta.user.email:
            usuario = filas[0]["usuarios"]
            if (
                usuario["estado_cuenta"] == "Activo"
                and usuario["correo"].casefold() == cuenta.user.email.casefold()
            ):
                return Usuario(id_usuario=int(usuario["id_usuario"]), rol=usuario["rol"])
    except Exception:
        pass
    return None


def guardar_foto_mascota(archivo_input: Any) -> str | None:
    """Valida extensión (.jpg, .jpeg, .png, .webp), guarda con timestamp y devuelve el nombre."""
    if archivo_input is None or not getattr(archivo_input, "filename", ""):
        return None

    nombre_original = os.path.basename(str(archivo_input.filename))
    extension = Path(nombre_original).suffix.lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        error_formulario("Formato no permitido. Solo se aceptan imágenes JPG, PNG o WEBP.")

    contenido: bytes = archivo_input.file.read()
    if not contenido:
        return None
    if len(contenido) > TAMANO_MAXIMO_BYTES:
        error_formulario("La foto supera el límite de 5 MB.")

    CARPETA_FOTOS.mkdir(parents=True, exist_ok=True)
    nombre_seguro = f"{int(time.time())}_{secrets.token_hex(6)}{extension}"
    ruta_destino = CARPETA_FOTOS / nombre_seguro

    with open(ruta_destino, "wb") as archivo_salida:
        archivo_salida.write(contenido)

    return nombre_seguro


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