from __future__ import annotations

import json
import logging
from typing import Any

import web
from postgrest.exceptions import APIError

from mvc.compartido.conexion import obtener_cliente
from mvc.compartido.sesion import Usuario

logger = logging.getLogger(__name__)
CAMPOS = "*,mascotas!inner(id_mascota,nombre,especie,foto,id_publicador,estado_adopcion)"


def mascota_disponible(identificador: int) -> dict[str, Any] | None:
    filas = (obtener_cliente().table("mascotas").select("nombre")
             .eq("id_mascota", identificador).eq("estado_adopcion", "Disponible").limit(1).execute().data)
    return filas[0] if filas else None


def consultar(usuario: Usuario, identificador: int | None = None) -> list[dict[str, Any]]:
    cliente = obtener_cliente()
    campo = "id_adoptante" if usuario["rol"] == "Adoptante" else "mascotas.id_publicador"
    filas: list[dict[str, Any]] = []
    while True:
        consulta = cliente.table("solicitudes").select(CAMPOS).eq(campo, usuario["id_usuario"])
        if identificador is not None:
            consulta = consulta.eq("id_solicitud", identificador)
        consulta = consulta.order("fecha_solicitud", desc=True).order("id_solicitud", desc=True)
        pagina = consulta.range(len(filas), len(filas) + 199).execute().data
        filas.extend(pagina)
        if not pagina or identificador is not None:
            return filas


def detalle(usuario: Usuario, identificador: int) -> dict[str, Any]:
    filas = consultar(usuario, identificador)
    if not filas:
        raise web.notfound("Recurso no encontrado o acceso denegado")
    return filas[0]


def activa(fila: dict[str, Any]) -> bool:
    return fila["estado_solicitud"] in ("Pendiente", "Aprobada") and fila["mascotas"]["estado_adopcion"] != "Adoptada"


def ejecutar(nombre: str, parametros: dict[str, Any]) -> Any:
    try:
        return obtener_cliente().rpc(nombre, parametros).execute().data
    except APIError as error:
        if error.code in ("PGRST202", "42703"):
            raise web.HTTPError("503 Service Unavailable", {"Content-Type": "text/plain; charset=utf-8"}, "Falta aplicar la actualización de base de datos correspondiente. Revisa los archivos SQL de hogares/vacunas y chat/salud. La operación no se completó.")
        if error.code == "P0001":
            raise web.HTTPError("409 Conflict", {"Content-Type": "text/plain; charset=utf-8"}, error.message)
        logger.error("Error 04 en %s (%s).", nombre, error.code)
        raise web.internalerror("No se pudo completar la operación.") from None


def enviar(usuario: int, mascota: int, respuestas: dict[str, Any]) -> None:
    # Copia limpia con tipos JSON puros: la base exige 2 fotos, permiso booleano y consentimiento.
    datos = json.loads(json.dumps(respuestas, default=str))
    hogar = datos.get("evaluacion_hogar") if isinstance(datos.get("evaluacion_hogar"), dict) else {}
    hogar["fotos"] = [foto for foto in hogar.get("fotos") or [] if isinstance(foto, dict) and foto.get("archivo")]
    hogar["permiso_vivienda"] = hogar.get("permiso_vivienda") in (True, "true", "si", 1)
    hogar["consentimiento"] = True  # el cuestionario no crea el borrador sin esta autorización
    datos["evaluacion_hogar"] = hogar
    if len(hogar["fotos"]) != 2:
        raise web.HTTPError("409 Conflict", {"Content-Type": "text/plain; charset=utf-8"},
                            "Las fotos del hogar ya no están disponibles. Vuelve a llenar el cuestionario y toma las dos fotos.")
    try:
        ejecutar("adopet_enviar_v2", {"actor": usuario, "mascota": mascota, "respuestas": datos})
    except web.HTTPError:
        logger.warning("Error 05: adopet_enviar_v2 rechazó la solicitud (fotos=%d, permiso=%s, claves=%s).",
                       len(hogar["fotos"]), type(hogar["permiso_vivienda"]).__name__, sorted(hogar))
        raise


def cambiar(usuario: int, solicitud: int, estado: str, motivo: str = "") -> None:
    ejecutar("maow_cambiar", {"actor": usuario, "solicitud": solicitud, "nuevo": estado, "motivo": motivo})


def cerrar_adopcion(solicitud: int) -> None:
    """Tras aprobar, deja la mascota como "Adoptada" aunque Supabase aún no
    tenga sql/20261209_adopcion_chat_fotos.sql (que ya lo hace por sí mismo)."""
    filas = obtener_cliente().table("solicitudes").select("id_mascota,estado_solicitud").eq("id_solicitud", solicitud).limit(1).execute().data
    if filas and filas[0]["estado_solicitud"] == "Aprobada":
        (obtener_cliente().table("mascotas").update({"estado_adopcion": "Adoptada"})
         .eq("id_mascota", filas[0]["id_mascota"]).neq("estado_adopcion", "Adoptada").execute())


def nombre_usuario(id_usuario: int) -> str:
    filas = obtener_cliente().table("usuarios").select("nombre_completo").eq("id_usuario", id_usuario).limit(1).execute().data
    return (filas[0].get("nombre_completo") or "").strip() if filas else ""


def aprobadas_sin_celebrar(id_adoptante: int) -> list[dict[str, Any]]:
    """Adopciones aprobadas del adoptante (para la celebración con fuegos artificiales)."""
    return (obtener_cliente().table("solicitudes").select("id_solicitud,mascotas!inner(id_mascota,nombre,foto)")
            .eq("id_adoptante", id_adoptante).eq("estado_solicitud", "Aprobada")
            .order("id_solicitud", desc=True).limit(5).execute().data)
