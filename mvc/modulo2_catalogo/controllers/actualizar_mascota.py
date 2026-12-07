import web
from mvc.compartido.validaciones import texto_claro, entero_rango
from .salud import datos_cuidado, fotos_vacunas
from mvc.compartido.archivos import VACUNAS, borrar_imagen

from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from mvc.modulo2_catalogo.controllers.comun import (
    csrf,
    denegar,
    eliminar_foto_fisica,
    error_formulario,
    guardar_foto_mascota,
    render,
    validar_csrf,
    validar_enlace,
)
from mvc.modulo2_catalogo.models.mascotas import actualizar_mascota, obtener_por_id


class ActualizarMascota:
    def GET(self, firma_mascota: str) -> str:
        usuario = validar_sesion(["Publicador"])
        id_mascota = validar_enlace(firma_mascota)
        mascota = obtener_por_id(id_mascota)

        if not mascota or int(mascota["id_publicador"]) != usuario["id_usuario"]:
            denegar()

        mascota["enlace"] = firmar(id_mascota)
        return render.actualizar_mascota(usuario, mascota, csrf())

    def POST(self, firma_mascota: str) -> None:
        usuario = validar_sesion(["Publicador"])
        id_mascota = validar_enlace(firma_mascota)
        mascota_actual = obtener_por_id(id_mascota)

        if not mascota_actual or int(mascota_actual["id_publicador"]) != usuario["id_usuario"]:
            denegar()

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

        try:
            for valor, etiqueta, limite in ((nombre, "Nombre", 80), (raza, "Raza", 50), (ubicacion, "Ubicación", 100), (personalidad, "Personalidad", 1500), (salud, "Salud", 1500), (vacunas, "Vacunas", 1500)):
                texto_claro(valor, etiqueta, 2, limite)
            cuidados = datos_cuidado(datos)
            comprobantes = fotos_vacunas(datos)
        except ValueError as error:
            error_formulario(str(error))

        campos: dict[str, object] = {
            "cuidados": cuidados,
            "fotos_vacunas": comprobantes or mascota_actual.get("fotos_vacunas", []),
            "nombre": nombre[:80],
            "especie": especie,
            "raza": raza[:50],
            "edad": int(edad_str),
            "tamano": tamano,
            "personalidad": personalidad,
            "salud": salud,
            "vacunas": vacunas,
            "ubicacion": ubicacion[:100],
        }

        try:
            nueva_foto = guardar_foto_mascota(datos.get("foto"))
        except web.HTTPError:
            for nombre in comprobantes:
                borrar_imagen(nombre, VACUNAS)
            raise
        if nueva_foto:
            campos["foto"] = nueva_foto

        actualizado = actualizar_mascota(id_mascota, usuario["id_usuario"], campos)
        if not actualizado:
            if nueva_foto:
                eliminar_foto_fisica(nueva_foto)
            for nombre in comprobantes:
                borrar_imagen(nombre, VACUNAS)
            error_formulario("No se pudo actualizar la mascota. Tus cambios no se guardaron.")
        if comprobantes:
            for nombre in mascota_actual.get("fotos_vacunas", []):
                borrar_imagen(nombre, VACUNAS)
        if actualizado and nueva_foto:
            eliminar_foto_fisica(str(mascota_actual.get("foto", "")))

        raise web.seeother("/mis_mascotas")