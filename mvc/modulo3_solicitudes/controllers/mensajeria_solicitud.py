import json
import logging

import web

from mvc.compartido.archivos import CHAT, borrar_imagen, guardar_imagen, leer_privada
from mvc.compartido.fotos_publicas import foto_url
from mvc.compartido.seguridad import firmar
from mvc.compartido.sesion import validar_sesion
from .comun import csrf, denegar, error_formulario, formulario, render, validar_enlace
from ..models.mensajes import admite_fotos, archivo_foto, enviar, enviar_foto, historial, pedir_foto
from ..models.solicitudes import detalle, nombre_usuario

logger = logging.getLogger(__name__)


def _foto_pendiente(mensajes: list[dict]) -> bool:
    """¿El refugio pidió una foto que el adoptante aún no envía?"""
    for mensaje in reversed(mensajes):
        if mensaje.get("tipo") == "foto" and not mensaje.get("propio_refugio"):
            return False
        if mensaje.get("tipo") == "pide_foto":
            return True
    return False


class MensajeriaSolicitud:
    def GET(self, enlace: str) -> str:
        solicitud = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador"])
        fila = detalle(usuario, solicitud)
        mensajes = historial(usuario["id_usuario"], solicitud)
        if web.input(formato="").formato == "json":
            web.header("Content-Type", "application/json")
            web.header("Cache-Control", "no-store")
            return json.dumps(mensajes)
        es_refugio = usuario["rol"] == "Publicador"
        for mensaje in mensajes:
            mensaje["propio_refugio"] = mensaje["propio"] == es_refugio
        mascota = fila["mascotas"]
        contacto = nombre_usuario(fila["id_adoptante"] if es_refugio else mascota["id_publicador"])
        contexto = {
            "enlace": enlace,
            "rol": usuario["rol"],
            "mascota": mascota["nombre"],
            "especie": mascota.get("especie") or "",
            "foto": foto_url(mascota["foto"]) if mascota.get("foto") else "",
            "contacto": contacto or ("Adoptante" if es_refugio else "Refugio"),
            "estado": fila["estado_solicitud"],
            "adoptada": mascota.get("estado_adopcion") == "Adoptada",
            "fotos": admite_fotos(),
            "foto_pendiente": not es_refugio and _foto_pendiente(mensajes),
            "enlace_mascota": firmar(mascota["id_mascota"]),
        }
        return render.mensajeria_solicitud(mensajes, csrf(), contexto)

    def POST(self, enlace: str) -> None:
        solicitud = validar_enlace(enlace)
        datos = formulario(foto={})
        usuario = validar_sesion(["Adoptante", "Publicador"])
        accion = datos.get("accion", "texto")
        if accion == "pide_foto":
            if usuario["rol"] != "Publicador":
                denegar()
            pedir_foto(usuario["id_usuario"], solicitud)
        elif accion == "foto":
            if datos.get("foto_origen") != "camara":
                error_formulario("Toma la foto con la cámara en este momento; no se aceptan fotos guardadas.")
            comentario = str(datos.get("contenido", "")).strip()
            if len(comentario) > 1000 or "\x00" in comentario:
                error_formulario("El comentario de la foto admite hasta 1000 caracteres.")
            try:
                nombre = guardar_imagen(datos.get("foto"), CHAT)
            except ValueError as error:
                error_formulario(str(error))
            try:
                enviar_foto(usuario["id_usuario"], solicitud, nombre, comentario)
            except Exception:
                borrar_imagen(nombre, CHAT)
                raise
        else:
            texto = str(datos.get("contenido", "")).strip()
            if not 1 <= len(texto) <= 4000 or "\x00" in texto:
                error_formulario("Escribe un mensaje de entre 1 y 4000 caracteres.")
            enviar(usuario["id_usuario"], solicitud, texto)
        if web.input(_method="get", formato="").formato == "json":
            web.header("Content-Type", "application/json")
            return json.dumps({"ok": True})
        raise web.seeother("/mensajeria_solicitud/" + enlace)


class FotoChat:
    def GET(self, enlace: str, id_mensaje: str) -> bytes:
        solicitud = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante", "Publicador"])
        detalle(usuario, solicitud)  # comprueba que la conversación es suya
        nombre = archivo_foto(solicitud, int(id_mensaje))
        if not nombre:
            denegar()
        web.header("Content-Type", "image/jpeg")
        web.header("Cache-Control", "private, max-age=3600")
        web.header("X-Content-Type-Options", "nosniff")
        web.header("Referrer-Policy", "no-referrer")
        return leer_privada(nombre, CHAT)
