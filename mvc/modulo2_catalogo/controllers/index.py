import web

from mvc.compartido.seguridad import firmar
from mvc.modulo2_catalogo.controllers.comun import obtener_usuario_opcional, render
from mvc.modulo2_catalogo.models.mascotas import listar_disponibles


class Index:
    def GET(self) -> str:
        usuario = obtener_usuario_opcional()
        if not usuario:
            raise web.seeother("/login")

        parametros = web.input(especie="", tamano="", ubicacion="", edad_max="")

        especie = str(parametros.especie).strip()
        tamano = str(parametros.tamano).strip()
        ubicacion = str(parametros.ubicacion).strip()
        edad_max = int(parametros.edad_max) if str(parametros.edad_max).isdigit() else None

        mascotas = listar_disponibles(
            especie=especie,
            tamano=tamano,
            ubicacion=ubicacion,
            edad_max=edad_max,
        )

        for mascota in mascotas:
            mascota["enlace"] = firmar(int(mascota["id_mascota"]))

        filtros = {
            "especie": especie,
            "tamano": tamano,
            "ubicacion": ubicacion,
            "edad_max": str(edad_max) if edad_max else "",
        }
        return render.index(usuario, mascotas, filtros)