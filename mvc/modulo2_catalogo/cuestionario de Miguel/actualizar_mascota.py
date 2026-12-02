import web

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

        campos: dict[str, object] = {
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

        nueva_foto = guardar_foto_mascota(datos.get("foto"))
        if nueva_foto:
            campos["foto"] = nueva_foto

        actualizado = actualizar_mascota(id_mascota, usuario["id_usuario"], campos)
        if actualizado and nueva_foto:
            eliminar_foto_fisica(str(mascota_actual.get("foto", "")))

        raise web.seeother("/mis_mascotas")