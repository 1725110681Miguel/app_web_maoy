import logging

import web

from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from mvc.modulo2_catalogo.controllers.comun import render
from mvc.modulo2_catalogo.models.mascotas import listar_disponibles

logger = logging.getLogger(__name__)


EDAD_MAXIMA_MESES = 360


def _entero_seguro(valor: str, maximo: int) -> int | None:
    """Convierte a entero solo dígitos ASCII (rechaza '²', vacíos y cadenas enormes)."""
    texto = valor.strip()
    if texto.isascii() and texto.isdigit() and len(texto) <= 6:
        return min(int(texto), maximo)
    return None


class Index:
    def GET(self) -> str:
        logger.info("Acceso a la página principal (Catálogo de mascotas)")
        usuario = validar_sesion(["Adoptante", "Publicador", "Admin"])
        web.header("Cache-Control", "no-store")

        parametros = web.input(especie="", tamano="", ubicacion="", edad_max="")

        especie = str(parametros.especie).strip()
        tamano = str(parametros.tamano).strip()
        ubicacion = str(parametros.ubicacion).strip()
        edad_max = _entero_seguro(str(parametros.edad_max), EDAD_MAXIMA_MESES)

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
            "edad_max": str(edad_max) if edad_max is not None else "",
        }
        return render.index(usuario, mascotas, filtros)