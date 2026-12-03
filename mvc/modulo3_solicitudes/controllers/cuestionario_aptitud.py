import logging

import web

from mvc.compartido.sesion import validar_sesion
from .comun import csrf, denegar, error_formulario, formulario, render, validar_enlace
from ..models.solicitudes import mascota_disponible

logger = logging.getLogger(__name__)


class CuestionarioAptitud:
    def GET(self, enlace: str) -> str:
        mascota = validar_enlace(enlace)
        validar_sesion(["Adoptante"])
        ficha = mascota_disponible(mascota)
        if not ficha:
            denegar()
        return render.cuestionario_aptitud(ficha["nombre"], csrf())

    def POST(self, enlace: str) -> str:
        mascota = validar_enlace(enlace)
        usuario = validar_sesion(["Adoptante"])
        datos = formulario(foto_exterior={}, foto_espacio={})
        ficha = mascota_disponible(mascota)
        if not ficha:
            denegar()
        def fallo(mensaje: str) -> str:
            web.ctx.status = "400 Bad Request"
            return str(render.cuestionario_aptitud(ficha["nombre"], csrf(), datos, mensaje))
        anterior = web.ctx.session.get("borrador")
        vivienda = datos.get("tipo_vivienda")
        patio = datos.get("tiene_patio")
        motivo = datos.get("motivo_adopcion", "").strip()
        if vivienda not in ("Casa propia", "Departamento", "Renta") or patio not in ("si", "no"):
            return fallo("Indica el tipo de vivienda y si cuentas con patio seguro.")
        if datos.get("familia_de_acuerdo") != "si" or datos.get("compromiso_gastos") != "si":
            return fallo("Para continuar necesitas acuerdo familiar y compromiso de cubrir los gastos.")
        if len(motivo) > 1500:
            return fallo("El motivo admite hasta 1500 caracteres.")
        from mvc.compartido.ubicacion import ubicacion_confirmada
        from mvc.compartido.archivos import PRIVADAS, guardar_imagen, borrar_imagen
        import time
        fotos = []
        try:
            lugar = ubicacion_confirmada(datos)
            horas = str(datos.get("horas_solo", ""))
            if not horas.isdigit() or not 0 <= int(horas) <= 24:
                raise ValueError("Indica cuántas horas al día estará sin compañía (0 a 24).")
            respuestas_extra = {}
            for campo in ("plan_cuidados", "seguridad_hogar", "otros_animales", "plan_emergencia"):
                valor = str(datos.get(campo, "")).strip()
                if not 10 <= len(valor) <= 1500:
                    raise ValueError("Completa las respuestas sobre cuidados, seguridad, convivencia y emergencias (10 a 1500 caracteres).")
                respuestas_extra[campo] = valor
            if datos.get("permiso_vivienda") != "si" or datos.get("consentimiento_evidencia") != "si":
                raise ValueError("Confirma el permiso para tener mascotas y autoriza compartir la evidencia con el refugio.")
            for campo, etiqueta in (("foto_exterior", "Exterior del hogar"), ("foto_espacio", "Espacio donde vivirá")):
                nombre = guardar_imagen(datos.get(campo), PRIVADAS)
                origen = "Cámara del navegador (declarado)" if datos.get(campo + "_origen") == "camara" else "Archivo adjunto"
                fotos.append({"archivo": nombre, "etiqueta": etiqueta, "origen": origen, "recibida": int(time.time())})
            hogar = dict(respuestas_extra, horas_solo=int(horas), ubicacion=lugar, fotos=fotos, permiso_vivienda=True, consentimiento=True)
        except ValueError as error:
            for foto in fotos:
                borrar_imagen(foto["archivo"], PRIVADAS)
            return fallo(str(error))
        if anterior:
            for foto in anterior.get("respuestas", {}).get("evaluacion_hogar", {}).get("fotos", []):
                borrar_imagen(foto["archivo"], PRIVADAS)
        web.ctx.session.borrador = {
            "usuario": usuario["id_usuario"], "mascota": mascota,
            "respuestas": {"evaluacion_hogar": hogar, "tipo_vivienda": vivienda, "tiene_patio": patio == "si",
                          "familia_de_acuerdo": True, "compromiso_gastos": True, "motivo_adopcion": motivo},
        }
        raise web.seeother("/enviar_solicitud/" + enlace)
