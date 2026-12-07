import logging
import os
from pathlib import Path

import web
from dotenv import load_dotenv

from mvc.compartido.ubicacion import BuscarDireccion
from mvc.compartido.archivos import EvidenciaHogar
from mvc.modulo1_autenticacion.controllers.cerrar_sesion import CerrarSesion
from mvc.modulo1_autenticacion.controllers.informacion import Informacion
from mvc.modulo1_autenticacion.controllers.login import Login
from mvc.modulo1_autenticacion.controllers.registro import Registro
from mvc.modulo2_catalogo.controllers.actualizar_mascota import ActualizarMascota
from mvc.modulo2_catalogo.controllers.detalle_mascota import DetalleMascota
from mvc.modulo2_catalogo.controllers.estilos import EstilosCatalogo
from mvc.modulo2_catalogo.controllers.index import Index
from mvc.modulo2_catalogo.controllers.mis_mascotas import MisMascotas
from mvc.modulo2_catalogo.controllers.publicar_mascota import PublicarMascota
from mvc.modulo2_catalogo.controllers.tungtungsahur import Tungtungsahur
from mvc.modulo3_solicitudes.controllers.detalle_solicitud import DetalleSolicitud
from mvc.modulo3_solicitudes.controllers.cancelar_solicitud import CancelarSolicitud
from mvc.modulo3_solicitudes.controllers.cuestionario_aptitud import CuestionarioAptitud
from mvc.modulo3_solicitudes.controllers.enviar_solicitud import EnviarSolicitud
from mvc.modulo3_solicitudes.controllers.evaluar_solicitud import EvaluarSolicitud
from mvc.modulo3_solicitudes.controllers.estilos import Estilos
from mvc.modulo3_solicitudes.controllers.lista_solicitudes import ListaSolicitudes
from mvc.modulo3_solicitudes.controllers.mensajeria_solicitud import MensajeriaSolicitud
from mvc.modulo3_solicitudes.controllers.programar_cita import ProgramarCita
from mvc.modulo4_seguimiento.controllers.foto_seguimiento import FotoSeguimiento
from mvc.modulo4_seguimiento.controllers.chat_seguimiento import ChatSeguimiento
from mvc.modulo4_seguimiento.controllers.auditar_seguimiento import AuditarSeguimiento
from mvc.modulo4_seguimiento.controllers.notificar_seguimiento import NotificarSeguimiento
from mvc.modulo4_seguimiento.controllers.subir_seguimiento import SubirSeguimiento
from mvc.modulo5_administracion.controllers.moderar_cuentas import ModerarCuentas

RAIZ = Path(__file__).resolve().parent
load_dotenv(RAIZ / ".env")
logging.basicConfig(filename=RAIZ / "aplicacion.log", level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S", encoding="utf-8")
logging.getLogger("httpx").setLevel(logging.WARNING)
web.config.debug = False
web.config.session_parameters.httponly = True
web.config.session_parameters.samesite = "Lax"
web.config.session_parameters.secure = os.getenv("COOKIE_SEGURA", "false").lower() == "true"

urls = (
    "/", "Index",
    "/buscar_direccion", "BuscarDireccion",
    r"/evidencia_hogar/([^/]+)/([0-9]+)", "EvidenciaHogar",
    r"/modulo2/estilos\.css", "EstilosCatalogo",
    "/mascota/(.*)", "DetalleMascota",
    "/mis_mascotas", "MisMascotas",
    "/publicar_mascota", "PublicarMascota",
    "/actualizar_mascota/(.*)", "ActualizarMascota",
    "/tungtungsahur", "Tungtungsahur",
    "/registro", "Registro",
    r"/(privacidad|terminos)", "Informacion",
    "/login", "Login",
    "/cerrar_sesion", "CerrarSesion",
    r"/modulo3/estilos\.css", "Estilos",
    "/cuestionario_aptitud/(.*)", "CuestionarioAptitud",
    "/enviar_solicitud/(.*)", "EnviarSolicitud",
    "/lista_solicitudes", "ListaSolicitudes",
    "/detalle_solicitud/(.*)", "DetalleSolicitud",
    "/cancelar_solicitud/(.*)", "CancelarSolicitud",
    "/evaluar_solicitud/(.*)", "EvaluarSolicitud",
    "/programar_cita/(.*)", "ProgramarCita",
    "/mensajeria_solicitud/(.*)", "MensajeriaSolicitud",
    "/foto_seguimiento/(.*)", "FotoSeguimiento",
    "/chat_seguimiento/(.*)", "ChatSeguimiento",
    "/subir_seguimiento", "SubirSeguimiento",
    "/subir_seguimiento/(.*)", "SubirSeguimiento",
    "/auditar_seguimiento", "AuditarSeguimiento",
    "/auditar_seguimiento/(.*)", "AuditarSeguimiento",
    "/notificar_seguimiento", "NotificarSeguimiento",
    "/moderar_cuentas", "ModerarCuentas",
    "/moderar_cuentas/(.*)", "ModerarCuentas",
)

app = web.application(urls, globals())
session = web.session.Session(app, web.session.DiskStore(str(RAIZ / "sessions")), initializer={"token": None})


def preparar_peticion() -> None:
    web.ctx.session = session
    web.ctx.usuario_actual = {}
    web.header("Cache-Control", "no-store")
    web.header("Referrer-Policy", "same-origin")
    web.header("X-Content-Type-Options", "nosniff")
    if int(web.ctx.env.get("CONTENT_LENGTH") or 0) > 22 * 1024 * 1024:
        raise web.HTTPError("413 Payload Too Large", {}, "El formulario supera 22 MB. Reduce las fotografías.")
    # Rutas relativas en Location para respetar el host real detrás de proxies (p. ej. Codespaces).
    web.ctx.home = web.ctx.homepath
    web.ctx.realhome = web.ctx.homepath


app.add_processor(web.loadhook(preparar_peticion))

if __name__ == "__main__":
    app.run()
