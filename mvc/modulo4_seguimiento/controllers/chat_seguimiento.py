import web
from mvc.compartido.conexion import obtener_cliente
from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from .comun import validar_enlace, denegar


class ChatSeguimiento:
    def GET(self, enlace: str) -> None:
        mascota = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador"])
        consulta = obtener_cliente().table("solicitudes").select("id_solicitud,id_adoptante,mascotas!inner(id_publicador)").eq("id_mascota", mascota).eq("estado_solicitud", "Aprobada")
        if usuario["rol"] == "Adoptante":
            consulta = consulta.eq("id_adoptante", usuario["id_usuario"])
        else:
            consulta = consulta.eq("mascotas.id_publicador", usuario["id_usuario"])
        filas = consulta.limit(1).execute().data
        if not filas:
            denegar()
        raise web.seeother("/mensajeria_solicitud/" + firmar(filas[0]["id_solicitud"]))
