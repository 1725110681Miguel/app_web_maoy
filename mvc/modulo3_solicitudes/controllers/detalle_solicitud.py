from mvc.compartido.sesion import validar_sesion
from .comun import render, validar_enlace
from ..models.solicitudes import detalle, activa


class DetalleSolicitud:
    def GET(self, enlace: str) -> str:
        identificador = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador"])
        fila = detalle(usuario, identificador)
        fila["enlace"] = enlace
        return render.detalle_solicitud(fila, activa(fila), usuario["rol"])
