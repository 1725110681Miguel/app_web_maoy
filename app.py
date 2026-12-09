import gzip
import logging
import os
import secrets
from pathlib import Path
from urllib.parse import urlparse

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
from mvc.compartido.errores import errores_amables
from mvc.modulo3_solicitudes.controllers.detalle_solicitud import DetalleSolicitud
from mvc.modulo3_solicitudes.controllers.cancelar_solicitud import CancelarSolicitud
from mvc.modulo3_solicitudes.controllers.cuestionario_aptitud import CuestionarioAptitud
from mvc.modulo3_solicitudes.controllers.enviar_solicitud import EnviarSolicitud
from mvc.modulo3_solicitudes.controllers.evaluar_solicitud import EvaluarSolicitud
from mvc.modulo3_solicitudes.controllers.estilos import Estilos
from mvc.modulo3_solicitudes.controllers.lista_solicitudes import ListaSolicitudes
from mvc.modulo3_solicitudes.controllers.mensajeria_solicitud import FotoChat, MensajeriaSolicitud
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

# ── Cookies de sesión ──────────────────────────────────────────────────────
# HttpOnly (JavaScript no puede leerla), SameSite=Lax (no viaja en peticiones
# POST de otros sitios), Secure en HTTPS y prefijo __Host- (solo este dominio,
# ruta "/", sin subdominios). Caduca tras 2 h de inactividad; la duración
# máxima absoluta (8 h) se controla en mvc/compartido/sesion.py.
COOKIE_SEGURA = os.getenv("COOKIE_SEGURA", "false").lower() == "true"
web.config.session_parameters.update(
    cookie_name="__Host-adopet_sesion" if COOKIE_SEGURA else "adopet_sesion",
    cookie_path="/",
    cookie_domain=None,
    httponly=True,
    samesite="Lax",
    secure=COOKIE_SEGURA,
    timeout=2 * 60 * 60,
    ignore_expiry=True,
    secret_key=os.getenv("SECRET_KEY") or secrets.token_hex(32),
)

SUPABASE_ORIGEN = ""
if os.getenv("SUPABASE_URL"):
    _url = urlparse(os.getenv("SUPABASE_URL", "").strip())
    SUPABASE_ORIGEN = f"{_url.scheme}://{_url.netloc}" if _url.scheme and _url.netloc else ""

# Política de seguridad de contenido: solo scripts propios (sin JavaScript en
# línea), imágenes propias o de Supabase Storage, mapas de OpenStreetMap y
# prohibido incrustar la aplicación en otros sitios (clickjacking).
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    f"img-src 'self' data: blob: {SUPABASE_ORIGEN}".strip(),
    "font-src 'self'",
    "connect-src 'self'",
    "media-src 'self' blob:",
    "frame-src https://www.openstreetmap.org",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])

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
    r"/foto_chat/([^/]+)/([0-9]+)", "FotoChat",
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

class Sesion(web.session.Session):
    """Sesión de web.py con identificadores de 256 bits generados con `secrets`."""

    def _generate_session_id(self):
        while True:
            identificador = secrets.token_hex(32)
            if identificador not in self.store:
                return identificador


CARPETA_SESIONES = RAIZ / "sessions"
CARPETA_SESIONES.mkdir(mode=0o700, exist_ok=True)
os.chmod(CARPETA_SESIONES, 0o700)  # solo el usuario del servidor puede leer las sesiones

app = web.application(urls, globals())
session = Sesion(app, web.session.DiskStore(str(CARPETA_SESIONES)), initializer={"token": None})


def preparar_peticion() -> None:
    web.ctx.session = session
    web.ctx.usuario_actual = {}
    web.header("Cache-Control", "no-store")
    web.header("Referrer-Policy", "same-origin")
    web.header("X-Content-Type-Options", "nosniff")
    web.header("X-Frame-Options", "DENY")
    web.header("Cross-Origin-Opener-Policy", "same-origin")
    web.header("Permissions-Policy", "camera=(self), geolocation=(self), microphone=(), payment=()")
    if not web.ctx.path.startswith("/tungtungsahur"):
        web.header("Content-Security-Policy", CSP)
    if COOKIE_SEGURA:
        web.header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if int(web.ctx.env.get("CONTENT_LENGTH") or 0) > 22 * 1024 * 1024:
        raise web.HTTPError("413 Payload Too Large", {}, "El formulario supera 22 MB. Reduce las fotografías.")
    # Rutas relativas en Location para respetar el host real detrás de proxies (p. ej. Codespaces).
    web.ctx.home = web.ctx.homepath
    web.ctx.realhome = web.ctx.homepath


app.add_processor(web.loadhook(preparar_peticion))
app.add_processor(errores_amables)


class EstaticosRapidos:
    """Envuelve el servidor de archivos estáticos de web.py para que el
    navegador los guarde en caché (los CSS/JS llevan ?v=N para invalidarla)
    y comprime con gzip los archivos de texto."""

    COMPRIMIBLES = (".css", ".js", ".svg", ".json", ".txt")

    def __init__(self, aplicacion, prefijo="/static/"):
        self.interno = _StaticOriginal(aplicacion, prefijo)
        self.prefijo = prefijo

    def __call__(self, environ, start_response):
        ruta = environ.get("PATH_INFO", "")
        if not ruta.startswith(self.prefijo):
            return self.interno(environ, start_response)
        versionado = "v=" in environ.get("QUERY_STRING", "")
        comprimir = ruta.endswith(self.COMPRIMIBLES) and "gzip" in environ.get("HTTP_ACCEPT_ENCODING", "")
        estado = {}

        def responder(status, headers, exc_info=None):
            estado["status"], estado["headers"] = status, [
                (k, v) for k, v in headers if k.lower() not in ("cache-control", "expires")
            ]
            estado["headers"] += [
                ("Cache-Control", "public, max-age=31536000, immutable" if versionado else "public, max-age=86400"),
                ("X-Content-Type-Options", "nosniff"),
            ]
            if not comprimir:
                return start_response(estado["status"], estado["headers"], exc_info)
            return lambda dato: None

        cuerpo = self.interno(environ, responder)
        if not comprimir:
            return cuerpo
        try:
            datos = b"".join(cuerpo)
        finally:
            if hasattr(cuerpo, "close"):
                cuerpo.close()
        headers = [(k, v) for k, v in estado["headers"] if k.lower() != "content-length"]
        if estado["status"].startswith("200") and datos:
            datos = gzip.compress(datos, 6)
            headers += [("Content-Encoding", "gzip"), ("Vary", "Accept-Encoding")]
        headers.append(("Content-Length", str(len(datos))))
        start_response(estado["status"], headers)
        return [datos]


_StaticOriginal = web.httpserver.StaticMiddleware
web.httpserver.StaticMiddleware = EstaticosRapidos

if __name__ == "__main__":
    app.run()
