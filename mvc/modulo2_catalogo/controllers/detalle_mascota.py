from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import consultar_sesion
from mvc.modulo2_catalogo.controllers.comun import (
    denegar,
    render,
    validar_enlace,
)
from mvc.modulo2_catalogo.models.mascotas import obtener_por_id


class DetalleMascota:
    def GET(self, firma_mascota: str) -> str:
        id_mascota = validar_enlace(firma_mascota)
        mascota = obtener_por_id(id_mascota)
        if not mascota:
            denegar()

        usuario = consultar_sesion()
        mascota["enlace"] = firmar(id_mascota)
        return render.detalle_mascota(usuario, mascota)