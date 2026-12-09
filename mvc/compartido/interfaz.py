import logging
import secrets
import threading
import time
from pathlib import Path

import web

logger = logging.getLogger(__name__)
# Las plantillas se compilan una sola vez (antes se recompilaban en cada página).
_render = web.template.render(str(Path(__file__).parent / "views"))
_pendientes: dict[int, tuple[float, int]] = {}
_candado = threading.Lock()
PENDIENTES_SEGUNDOS = 120


def _reportes_pendientes(id_usuario: int) -> int:
    """Recordatorios de salud del adoptante, con caché breve por usuario."""
    ahora = time.monotonic()
    with _candado:
        guardado = _pendientes.get(id_usuario)
    if guardado and guardado[0] > ahora:
        return guardado[1]
    from mvc.modulo4_seguimiento.models.seguimientos import adopciones_adoptante
    try:
        cantidad = sum(a["atrasado"] for a in adopciones_adoptante(id_usuario))
    except Exception:
        logger.warning("No se pudieron consultar los recordatorios de salud.")
        return 0
    with _candado:
        if len(_pendientes) > 5000:
            _pendientes.clear()
        _pendientes[id_usuario] = (ahora + PENDIENTES_SEGUNDOS, cantidad)
    return cantidad


_aprobadas: dict[int, tuple[float, list[dict]]] = {}
APROBADAS_SEGUNDOS = 30


def _adopciones_aprobadas(id_usuario: int) -> list[dict]:
    """Adopciones aprobadas del adoptante para celebrarlas (una sola vez, lo controla el navegador)."""
    ahora = time.monotonic()
    with _candado:
        guardado = _aprobadas.get(id_usuario)
    if guardado and guardado[0] > ahora:
        return guardado[1]
    from mvc.compartido.fotos_publicas import foto_url
    from mvc.compartido.seguridad import firmar
    from mvc.modulo3_solicitudes.models.solicitudes import aprobadas_sin_celebrar
    try:
        filas = aprobadas_sin_celebrar(id_usuario)
    except Exception:
        logger.warning("No se pudieron consultar las adopciones aprobadas.")
        return []
    lista = [{
        "id": fila["id_solicitud"],
        "mascota": fila["mascotas"]["nombre"],
        "foto": foto_url(fila["mascotas"]["foto"]) if fila["mascotas"].get("foto") else "",
        "chat": "/mensajeria_solicitud/" + firmar(fila["id_solicitud"]),
    } for fila in filas]
    with _candado:
        if len(_aprobadas) > 5000:
            _aprobadas.clear()
        _aprobadas[id_usuario] = (ahora + APROBADAS_SEGUNDOS, lista)
    return lista


def olvidar_pendientes(id_usuario: int) -> None:
    with _candado:
        _pendientes.pop(int(id_usuario), None)


def navegacion() -> str:
    sesion = getattr(web.ctx, "session", {})
    rol = getattr(web.ctx, "usuario_actual", {}).get("rol", "")
    if rol and not sesion.get("csrf"):
        sesion.csrf = secrets.token_hex(32)
    pendientes = 0
    aprobadas: list[dict] = []
    usuario = getattr(web.ctx, "usuario_actual", {})
    if rol == "Adoptante" and usuario.get("id_usuario"):
        pendientes = _reportes_pendientes(int(usuario["id_usuario"]))
        aprobadas = _adopciones_aprobadas(int(usuario["id_usuario"]))
    return str(_render.navegacion(rol, sesion.get("csrf", ""), pendientes, aprobadas))


def direccion(refugio: bool = False) -> str:
    return str(_render.direccion(refugio))
