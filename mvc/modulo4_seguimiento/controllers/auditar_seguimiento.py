import logging

import web

from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from .comun import csrf, denegar, error_formulario, formulario, render, validar_enlace
from ..models.seguimientos import aplicar_auditoria, detalle_auditoria, listar_auditoria

logger = logging.getLogger(__name__)
DICTAMENES_VALIDOS = ("Sin Novedad", "En Inspección", "Rescatado", "Falsa Alarma")


class AuditarSeguimiento:
    """Controlador RF18: supervisión de evidencias, alertas de maltrato y dictamen admin."""

    def GET(self, enlace: str = "") -> str:
        if enlace.startswith("mascota/"):
            id_mascota = validar_enlace(enlace.removeprefix("mascota/"))
            usuario = validar_sesion(["Publicador", "Admin"])
            filas = listar_auditoria(usuario, id_mascota=id_mascota)
            if not filas and usuario["rol"] == "Publicador":
                logger.info("Consulta sin resultados o sin propiedad para mascota en auditoría.")
            for fila in filas:
                fila["enlace"] = firmar(int(fila["id_seguimiento"]))
                fila["enlace_mascota"] = firmar(int(fila["id_mascota"]))
            return str(render.auditar_seguimiento(usuario["rol"], filas, "todos", True))

        if enlace:
            id_seguimiento = validar_enlace(enlace)
            usuario = validar_sesion(["Publicador", "Admin"])
            fila = detalle_auditoria(usuario, id_seguimiento)
            fila["enlace"] = enlace
            fila["enlace_mascota"] = firmar(int(fila["id_mascota"]))
            return str(render.auditar_detalle(usuario["rol"], fila, csrf()))

        usuario = validar_sesion(["Publicador", "Admin"])
        filtro = str(web.input(filtro="todos").get("filtro", "todos"))
        solo_alertas = False
        filas = listar_auditoria(usuario, solo_alertas=solo_alertas)
        for fila in filas:
            fila["enlace"] = firmar(int(fila["id_seguimiento"]))
            fila["enlace_mascota"] = firmar(int(fila["id_mascota"]))
        return str(render.auditar_seguimiento(usuario["rol"], filas, "alertas" if solo_alertas else "todos", False))

    def POST(self, enlace: str = "") -> None:
        raise web.nomethod()
