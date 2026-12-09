from __future__ import annotations

import logging
import os
import time

import httpx
import web
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from mvc.compartido.conexion import obtener_cliente
from mvc.modulo3_solicitudes.models.solicitudes import ejecutar

logger = logging.getLogger(__name__)

# Funciones de chat, de la más nueva a la más antigua:
# - adopet_chat_v3 (sql/20261209_adopcion_chat_fotos.sql): fotos y peticiones de foto.
# - adopet_chat_salud (sql/20261204_chat_salud.sql): chat también después de adoptar.
# - maow_chat (sql/modulo3.sql): versión original.
# Si una actualización aún no se aplicó en Supabase, se usa la anterior.
FUNCIONES = ("adopet_chat_v3", "adopet_chat_salud", "maow_chat")
SQL_FOTOS = "sql/20261209_adopcion_chat_fotos.sql"
_detectada: tuple[float, str] | None = None
REVISAR_SEGUNDOS = 300


def _detectar() -> str:
    """Elige la función de chat más reciente que exista en Supabase.

    Si falta la más nueva, vuelve a revisar cada 5 minutos para que el chat
    con fotos se active solo en cuanto se ejecute el SQL, sin reiniciar."""
    global _detectada
    ahora = time.monotonic()
    if _detectada and (_detectada[1] == FUNCIONES[0] or _detectada[0] > ahora):
        return _detectada[1]
    try:
        url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
        clave = os.environ["SUPABASE_KEY"]
        rutas = httpx.get(url, headers={"apikey": clave, "Authorization": "Bearer " + clave}, timeout=10).json().get("paths", {})
        disponibles = {ruta[5:] for ruta in rutas if ruta.startswith("/rpc/")}
    except Exception:
        logger.warning("No se pudo consultar qué funciones de chat existen.")
        return _detectada[1] if _detectada else FUNCIONES[1]
    elegida = next((nombre for nombre in FUNCIONES if nombre in disponibles), FUNCIONES[-1])
    if elegida != FUNCIONES[0]:
        logger.warning("Falta %s en Supabase; el chat usa %s (sin fotos).", SQL_FOTOS, elegida)
    _detectada = (ahora + REVISAR_SEGUNDOS, elegida)
    return elegida


def admite_fotos() -> bool:
    return _detectar() == FUNCIONES[0]


def _chat(actor: int, solicitud: int, texto: str | None, foto: str | None = None, tipo: str = "texto") -> Any:
    funcion = _detectar()
    parametros: dict[str, Any] = {"actor": actor, "solicitud": solicitud, "texto": texto}
    if funcion == FUNCIONES[0]:
        parametros.update(foto=foto, tipo=tipo)
    elif tipo != "texto":
        raise web.HTTPError("503 Service Unavailable", {"Content-Type": "text/plain; charset=utf-8"},
                            f"Para enviar o pedir fotos en el chat ejecuta {SQL_FOTOS} en el SQL Editor de Supabase.")
    return ejecutar(funcion, parametros)


ZONA = ZoneInfo("America/Mexico_City")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def fecha_legible(valor: Any) -> str:
    """'2026-12-09T16:35:40.12+00:00' → '9 dic 2026, 10:35'."""
    try:
        momento = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return str(valor or "")
    if momento.tzinfo is not None:
        momento = momento.astimezone(ZONA)
    return f"{momento.day} {MESES[momento.month - 1]} {momento.year}, {momento:%H:%M}"


def historial(actor: int, solicitud: int) -> list[dict[str, Any]]:
    mensajes = _chat(actor, solicitud, None) or []
    for mensaje in mensajes:
        mensaje["fecha_envio"] = fecha_legible(mensaje.get("fecha_envio"))
        mensaje.setdefault("tipo", "texto")
        mensaje.setdefault("foto", False)
        mensaje.setdefault("id", 0)
    return mensajes


def enviar(actor: int, solicitud: int, contenido: str) -> None:
    _chat(actor, solicitud, contenido)


def enviar_foto(actor: int, solicitud: int, archivo: str, comentario: str = "") -> None:
    _chat(actor, solicitud, comentario or None, foto=archivo, tipo="foto")


def pedir_foto(actor: int, solicitud: int) -> None:
    _chat(actor, solicitud, None, tipo="pide_foto")


def archivo_foto(solicitud: int, id_mensaje: int) -> str | None:
    filas = (obtener_cliente().table("mensajes").select("foto")
             .eq("id_solicitud", solicitud).eq("id_mensaje", id_mensaje).limit(1).execute().data)
    return filas[0]["foto"] if filas and filas[0].get("foto") else None
