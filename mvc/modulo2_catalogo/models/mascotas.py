from __future__ import annotations

import logging
from typing import Any, TypedDict

from mvc.compartido.conexion import obtener_cliente

logger = logging.getLogger(__name__)


class MascotaDict(TypedDict, total=False):
    id_mascota: int
    id_publicador: int
    nombre: str
    especie: str
    raza: str
    edad: int
    tamano: str
    personalidad: str
    salud: str
    vacunas: str
    ubicacion: str
    foto: str
    estado_adopcion: str
    fecha_publicacion: str
    usuarios: dict[str, Any]


def listar_disponibles(
    especie: str = "",
    tamano: str = "",
    ubicacion: str = "",
    edad_max: int | None = None,
) -> list[MascotaDict]:
    try:
        cliente = obtener_cliente()
        consulta = (
            cliente.table("mascotas")
            .select("*, usuarios!inner(nombre_completo, rol)")
            .eq("estado_adopcion", "Disponible")
            .order("fecha_publicacion", desc=True)
        )
        if especie in ("Perro", "Gato"):
            consulta = consulta.eq("especie", especie)
        if tamano in ("Chico", "Mediano", "Grande"):
            consulta = consulta.eq("tamano", tamano)
        texto = ubicacion.strip()
        if texto:
            # Se escapan \, % y _ para que se busquen como texto literal y no como comodines.
            literal = texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            consulta = consulta.ilike("ubicacion", f"%{literal}%")
        if edad_max is not None and edad_max >= 0:
            consulta = consulta.lte("edad", edad_max)

        return consulta.execute().data or []
    except Exception as error:
        logger.error("Error 20 al listar catálogo (%s): %s", type(error).__name__, error)
        return []


def obtener_por_id(id_mascota: int) -> MascotaDict | None:
    try:
        cliente = obtener_cliente()
        respuesta = (
            cliente.table("mascotas")
            .select("*, usuarios!inner(id_usuario, nombre_completo, rol)")
            .eq("id_mascota", id_mascota)
            .limit(1)
            .execute()
        )
        return respuesta.data[0] if respuesta.data else None
    except Exception as error:
        logger.error("Error 21 al obtener mascota %s (%s): %s", id_mascota, type(error).__name__, error)
        return None


def listar_por_publicador(id_publicador: int) -> list[MascotaDict]:
    try:
        cliente = obtener_cliente()
        respuesta = (
            cliente.table("mascotas")
            .select("*")
            .eq("id_publicador", id_publicador)
            .order("fecha_publicacion", desc=True)
            .execute()
        )
        return respuesta.data or []
    except Exception as error:
        logger.error("Error 22 al listar mascotas del publicador %s (%s)", id_publicador, type(error).__name__)
        return []


def crear_mascota(datos: dict[str, Any]) -> bool:
    try:
        cliente = obtener_cliente()
        return bool(cliente.table("mascotas").insert(datos).execute().data)
    except Exception as error:
        logger.error("Error 23 al publicar mascota (%s): %s", type(error).__name__, error)
        return False


def actualizar_mascota(id_mascota: int, id_publicador: int, datos: dict[str, Any]) -> bool:
    try:
        cliente = obtener_cliente()
        respuesta = (
            cliente.table("mascotas")
            .update(datos)
            .eq("id_mascota", id_mascota)
            .eq("id_publicador", id_publicador)
            .execute()
        )
        return bool(respuesta.data)
    except Exception as error:
        logger.error("Error 24 al actualizar mascota %s (%s): %s", id_mascota, type(error).__name__, error)
        return False