import logging

import web

from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import consultar_sesion
from mvc.modulo1_autenticacion.controllers.login import Login
from mvc.modulo2_catalogo.controllers.comun import render
from mvc.modulo2_catalogo.models.mascotas import listar_disponibles

logger = logging.getLogger(__name__)


class Index:
    def GET(self) -> str:
        logger.info("Acceso a la página principal (Catálogo de mascotas)")
        usuario = consultar_sesion()
        if usuario is None:
            return Login().GET()
        if usuario["rol"] == "Publicador":
            raise web.seeother("/mis_mascotas")
        if usuario["rol"] == "Admin":
            raise web.seeother("/moderar_cuentas")
        web.header("Cache-Control", "no-store")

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