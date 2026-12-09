"""Página de error amable.

Los controladores responden a errores esperados (formulario caducado,
conversación cerrada, recurso inexistente...) con un texto plano corto.
Este procesador convierte esas respuestas en una página con el diseño de la
aplicación, sin cambiar el código de estado ni el mensaje.
"""
from __future__ import annotations

import html
from urllib.parse import urlsplit

import web

TITULOS = {
    400: "Revisa los datos",
    403: "El formulario caducó",
    404: "No encontramos esta página",
    409: "No se pudo completar",
    413: "Archivo demasiado grande",
    503: "Servicio en mantenimiento",
}


def _volver() -> str:
    """Ruta de la página anterior, solo si es del mismo sitio."""
    anterior = web.ctx.env.get("HTTP_REFERER", "")
    partes = urlsplit(anterior)
    if not anterior or partes.netloc != web.ctx.env.get("HTTP_HOST", ""):
        return ""
    ruta = partes.path or "/"
    if ruta == web.ctx.path:
        return ""
    return ruta + ("?" + partes.query if partes.query else "")


def _pagina(codigo: int, mensaje: str) -> str:
    titulo = TITULOS.get(codigo, "Algo salió mal" if codigo >= 500 else "No se pudo continuar")
    volver = _volver()
    boton_volver = f'<a class="btn btn-contorno" href="{html.escape(volver)}">Volver</a>' if volver else ""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{html.escape(titulo)} · AdoPetMyao</title>
    <link rel="icon" href="/static/imagenes/favicon.svg?v=17" type="image/svg+xml">
    <link rel="stylesheet" href="/static/css/estilos.css?v=17">
</head>
<body class="pagina-error">
    <main class="error-caja">
        <img src="/static/imagenes/logo.svg?v=17" width="72" height="72" alt="AdoPetMyao">
        <p class="eyebrow">ERROR {codigo}</p>
        <h1>{html.escape(titulo)}</h1>
        <div data-avisos><p class="alerta error" role="alert">{html.escape(mensaje)}</p></div>
        <div class="acciones">{boton_volver}<a class="btn btn-primario" href="/">Ir al inicio</a></div>
    </main>
</body>
</html>"""


def errores_amables(manejador):
    try:
        return manejador()
    except web.HTTPError as error:
        try:
            codigo = int(str(web.ctx.status).split()[0])
        except (ValueError, IndexError):
            raise error
        cabeceras = dict((k.lower(), v) for k, v in web.ctx.headers)
        tipo = cabeceras.get("content-type", "")
        es_html = "text/html" in web.ctx.env.get("HTTP_ACCEPT", "") or not web.ctx.env.get("HTTP_ACCEPT")
        if (codigo < 400 or "json" in tipo or web.input(_method="get").get("formato") == "json"
                or web.ctx.path.startswith("/static/") or not es_html):
            raise error
        mensaje = error.data.decode("utf-8", "replace") if isinstance(error.data, bytes) else str(error.data or "")
        if mensaje.lstrip().startswith("<") or mensaje.strip().lower() in ("not found", "forbidden", "bad request"):
            mensaje = "El recurso no existe o no tienes acceso."
        elif mensaje.strip().lower() == "internal server error":
            mensaje = "Ocurrió un problema inesperado. Intenta de nuevo en unos momentos."
        web.ctx.headers = [(k, v) for k, v in web.ctx.headers if k.lower() != "content-type"]
        web.header("Content-Type", "text/html; charset=utf-8")
        error.data = _pagina(codigo, mensaje.strip() or "Intenta de nuevo en unos momentos.")
        raise error
