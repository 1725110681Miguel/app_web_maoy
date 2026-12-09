from __future__ import annotations

import hashlib
import hmac
import logging
import threading
import time
from typing import Any, Dict, Optional, Sequence, Tuple, TypedDict

import web

from mvc.compartido.conexion import obtener_cliente

logger = logging.getLogger(__name__)

# Duración máxima de una sesión aunque el usuario siga activo (la inactividad
# se controla con `timeout` de web.py en app.py).
DURACION_MAXIMA = 8 * 60 * 60
# Segundos durante los que se reutiliza la verificación del token contra
# Supabase. Al suspender una cuenta, su sesión deja de valer en ≤ este tiempo.
CACHE_SEGUNDOS = 30

_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_candado = threading.Lock()


class Usuario(TypedDict):
    id_usuario: int
    rol: str


def huella_token(token: str) -> str:
    """Huella SHA-256 del token JWT que se guarda en `sesiones_abiertas`.

    El JWT completo puede superar los 512 caracteres de la columna `token`,
    así que se guarda su huella (64 caracteres). Si alguien lee la tabla, no
    obtiene tokens utilizables.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def huella_navegador() -> str:
    """Huella del navegador (User-Agent) para atar la sesión al equipo que la abrió."""
    agente = str(web.ctx.env.get("HTTP_USER_AGENT", ""))[:512]
    return hashlib.sha256(agente.encode("utf-8")).hexdigest()


def recordar_verificacion(token: str, usuario: Dict[str, Any]) -> None:
    with _candado:
        _cache[huella_token(token)] = (time.monotonic() + CACHE_SEGUNDOS, dict(usuario))
        if len(_cache) > 5000:
            ahora = time.monotonic()
            for clave in [k for k, (vence, _) in _cache.items() if vence < ahora]:
                _cache.pop(clave, None)


def olvidar_verificacion(token: Optional[str]) -> None:
    if token:
        with _candado:
            _cache.pop(huella_token(token), None)


def _usuario_verificado(token: str) -> Optional[Dict[str, Any]]:
    """Fila del usuario dueño del token si es válido en Supabase Auth y en
    `sesiones_abiertas` (usa la caché corta si está vigente)."""
    huella = huella_token(token)
    with _candado:
        guardado = _cache.get(huella)
    if guardado and guardado[0] > time.monotonic():
        return guardado[1]
    cliente = obtener_cliente()
    cuenta = cliente.auth.get_user(token)
    filas = (
        cliente.table("sesiones_abiertas")
        .select("usuarios!inner(id_usuario,rol,correo,estado_cuenta)")
        .eq("token", huella)
        .limit(1)
        .execute().data
    )
    if not (filas and cuenta and cuenta.user and cuenta.user.email):
        olvidar_verificacion(token)
        return None
    usuario = filas[0]["usuarios"]
    if usuario["correo"].casefold() != cuenta.user.email.casefold():
        return None
    recordar_verificacion(token, usuario)
    return usuario


def sesion_vigente(sesion: Any) -> bool:
    """Caducidad absoluta y vínculo con el navegador que inició sesión."""
    inicio = sesion.get("inicio")
    if not isinstance(inicio, (int, float)) or time.time() - inicio > DURACION_MAXIMA:
        return False
    esperado = sesion.get("navegador") or ""
    return bool(esperado) and hmac.compare_digest(esperado, huella_navegador())


def consultar_sesion(roles_permitidos: Optional[Sequence[str]] = None) -> Optional[Usuario]:
    """Devuelve el usuario si la sesión de web.py tiene un token vigente en
    Supabase Auth y registrado en `sesiones_abiertas`; si no, None."""
    sesion = web.ctx.session
    token = sesion.get("token")
    if not token:
        return None
    if not sesion_vigente(sesion):
        logger.info("Sesión caducada o usada desde otro navegador.")
        olvidar_verificacion(token)
        try:
            from mvc.modulo1_autenticacion.models import sesiones
            from mvc.modulo1_autenticacion.models.usuarios import revocar_token_auth
            sesiones.cerrar(token)
            revocar_token_auth(token)
        finally:
            sesion.token = None
        return None
    try:
        usuario = _usuario_verificado(token)
        if (
            usuario
            and usuario["estado_cuenta"] == "Activo"
            and (roles_permitidos is None or usuario["rol"] in roles_permitidos)
        ):
            web.ctx.usuario_actual = Usuario(id_usuario=int(usuario["id_usuario"]), rol=usuario["rol"])
            return web.ctx.usuario_actual
    except Exception as error:
        logger.warning("Error 03 al comprobar la sesión (%s).", type(error).__name__)
    return None


def validar_sesion(roles_permitidos: list[str]) -> Usuario:
    usuario = consultar_sesion(roles_permitidos)
    if usuario is None:
        raise web.seeother("/login")
    return usuario


# ── Límite de intentos de inicio de sesión (fuerza bruta) ──────────────────
INTENTOS_MAXIMOS = 5
VENTANA_SEGUNDOS = 15 * 60
_intentos: Dict[str, list] = {}


def _clave_intento(correo: str) -> str:
    ip = str(web.ctx.get("ip") or "")
    return hashlib.sha256(f"{ip}|{correo.casefold()}".encode("utf-8")).hexdigest()


def bloqueo_restante(correo: str) -> int:
    """Segundos que faltan para poder intentar de nuevo (0 si no hay bloqueo)."""
    ahora = time.time()
    with _candado:
        recientes = [t for t in _intentos.get(_clave_intento(correo), []) if ahora - t < VENTANA_SEGUNDOS]
        if recientes:
            _intentos[_clave_intento(correo)] = recientes
        else:
            _intentos.pop(_clave_intento(correo), None)
    if len(recientes) >= INTENTOS_MAXIMOS:
        return int(VENTANA_SEGUNDOS - (ahora - recientes[0])) + 1
    return 0


def registrar_fallo(correo: str) -> None:
    with _candado:
        _intentos.setdefault(_clave_intento(correo), []).append(time.time())
        if len(_intentos) > 10000:
            _intentos.clear()


def limpiar_fallos(correo: str) -> None:
    with _candado:
        _intentos.pop(_clave_intento(correo), None)
