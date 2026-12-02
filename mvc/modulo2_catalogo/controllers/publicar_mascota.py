import web

from mvc.compartido.sesion import validar_sesion
from mvc.modulo2_catalogo.controllers.comun import (
    csrf,
    error_formulario,
    guardar_foto_mascota,
    render,
    validar_csrf,
)
from mvc.modulo2_catalogo.models.mascotas import crear_mascota


class PublicarMascota:
    def GET(self) -> str:
        usuario = validar_sesion(["Publicador"])
        return render.publicar_mascota(usuario, csrf())

    def POST(self) -> None:
        usuario = validar_sesion(["Publicador"])
        datos = web.input(foto={})
        validar_csrf(datos)

        nombre = str(datos.get("nombre", "")).strip()
        especie = str(datos.get("especie", "")).strip()
        raza = str(datos.get("raza", "")).strip()
        edad_str = str(datos.get("edad", "")).strip()
        tamano = str(datos.get("tamano", "")).strip()
        personalidad = str(datos.get("personalidad", "")).strip()
        salud = str(datos.get("salud", "")).strip()
        vacunas = str(datos.get("vacunas", "")).strip()
        ubicacion = str(datos.get("ubicacion", "")).strip()

        if not all([nombre, especie, raza, edad_str, tamano, personalidad, salud, vacunas, ubicacion]):
            error_formulario("Todos los campos son obligatorios.")
        if especie not in ("Perro", "Gato") or tamano not in ("Chico", "Mediano", "Grande"):
            error_formulario("Especie o tamaño no válidos.")
        if not edad_str.isdigit() or not (0 <= int(edad_str) <= 360):
            error_formulario("La edad en meses debe estar entre 0 y 360.")

        nombre_foto = guardar_foto_mascota(datos.get("foto")) or "mascota_default.webp"

        creado = crear_mascota(
            {
                "id_publicador": usuario["id_usuario"],
                "nombre": nombre[:80],
                "especie": especie,
                "raza": raza[:50],
                "edad": int(edad_str),
                "tamano": tamano,
                "personalidad": personalidad,
                "salud": salud,
                "vacunas": vacunas,
                "ubicacion": ubicacion[:100],
                "foto": nombre_foto,
                "estado_adopcion": "Disponible",
            }
        )
        if not creado:
            error_formulario("No se pudo guardar la mascota.")

        raise web.seeother("/mis_mascotas")