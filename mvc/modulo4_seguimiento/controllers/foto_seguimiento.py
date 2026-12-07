import web
from mvc.compartido.sesion import validar_sesion
from mvc.compartido.conexion import obtener_cliente
from .comun import validar_enlace
from ..models.seguimientos import detalle_auditoria


class FotoSeguimiento:
    def GET(self, enlace: str) -> bytes:
        identificador = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador", "Admin"])
        fila = detalle_auditoria(usuario, identificador)
        try:
            contenido = obtener_cliente().storage.from_("seguimientos-privados").download(fila["foto_evidencia"])
        except Exception:
            raise web.notfound("Fotografía no disponible.")
        import mimetypes
        web.header("Content-Type", mimetypes.guess_type(fila["foto_evidencia"])[0] or "image/jpeg")
        web.header("Cache-Control", "private, no-store")
        web.header("X-Content-Type-Options", "nosniff")
        return contenido
