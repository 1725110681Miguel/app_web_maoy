import web
from mvc.compartido.validaciones import texto_claro, entero_rango
from .salud import datos_cuidado, fotos_vacunas
from mvc.compartido.archivos import VACUNAS, borrar_imagen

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
        datos = web.input(foto={}, fotos_vacunas=[])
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
        if max(len(personalidad), len(salud), len(vacunas)) > 1500:
            error_formulario("Las descripciones admiten hasta 1500 caracteres.")
        if especie not in ("Perro", "Gato") or tamano not in ("Chico", "Mediano", "Grande"):
            error_formulario("Especie o tamaño no válidos.")
        if not entero_rango(edad_str, 0, 360):
            error_formulario("La edad en meses debe estar entre 0 y 360.")

        if not getattr(datos.get("foto"), "filename", ""):
            error_formulario("Adjunta una fotografía de la mascota.")
        try:
            for valor, etiqueta, limite in ((nombre, "Nombre", 80), (raza, "Raza", 50), (ubicacion, "Ubicación", 100), (personalidad, "Personalidad", 1500), (salud, "Salud", 1500), (vacunas, "Vacunas", 1500)):
                texto_claro(valor, etiqueta, 2, limite)
            cuidados = datos_cuidado(datos)
            comprobantes = fotos_vacunas(datos)
        except ValueError as error:
            error_formulario(str(error))

        try:
            nombre_foto = guardar_foto_mascota(datos.get("foto")) or "mascota_default.webp"
        except web.HTTPError:
            for nombre in comprobantes:
                borrar_imagen(nombre, VACUNAS)
            raise

        creado = crear_mascota(
            {
                "id_publicador": usuario["id_usuario"],
                "cuidados": cuidados,
                "fotos_vacunas": comprobantes,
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
            from .comun import eliminar_foto_fisica
            eliminar_foto_fisica(nombre_foto)
            for nombre in comprobantes:
                borrar_imagen(nombre, VACUNAS)
            error_formulario("No se pudo guardar la mascota. Revisa la conexión y que esté aplicada la migración de hogares y vacunas.")

        raise web.seeother("/mis_mascotas")