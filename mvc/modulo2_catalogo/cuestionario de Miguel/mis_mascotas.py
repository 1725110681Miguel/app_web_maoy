from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from mvc.modulo2_catalogo.controllers.comun import render
from mvc.modulo2_catalogo.models.mascotas import listar_por_publicador


class MisMascotas:
    def GET(self) -> str:
        usuario = validar_sesion(["Publicador"])
        mascotas = listar_por_publicador(usuario["id_usuario"])
        for mascota in mascotas:
            mascota["enlace"] = firmar(int(mascota["id_mascota"]))
        return render.mis_mascotas(usuario, mascotas)