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

        parametros = web.input(especie="", tamano="", ubicacion="", edad_max="", lat="", lon="")

        especie = str(parametros.especie).strip()
        tamano = str(parametros.tamano).strip()
        ubicacion = str(parametros.ubicacion).strip()
        from mvc.compartido.validaciones import entero_rango
        if parametros.edad_max and not entero_rango(parametros.edad_max, 0, 360):
            raise web.badrequest("La edad máxima debe ser un número entero entre 0 y 360 meses.")
        edad_max = int(parametros.edad_max) if parametros.edad_max else None

        mascotas = listar_disponibles(
            especie=especie,
            tamano=tamano,
            ubicacion="",
            edad_max=edad_max,
        )

        from mvc.compartido.cercania import ordenar_cercania
        punto = ordenar_cercania(mascotas, parametros.lat, parametros.lon)
        for mascota in mascotas:
            mascota["enlace"] = firmar(int(mascota["id_mascota"]))

        filtros = {
            "lat": str(punto[0]) if punto else "",
            "lon": str(punto[1]) if punto else "",
            "especie": especie,
            "tamano": tamano,
            "ubicacion": ubicacion,
            "edad_max": str(edad_max) if edad_max else "",
        }
        return render.index(usuario, mascotas, filtros)