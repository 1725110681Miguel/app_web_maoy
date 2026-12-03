from pathlib import Path
import web
import secrets


def navegacion() -> str:
    sesion = getattr(web.ctx, "session", {})
    rol = getattr(web.ctx, "usuario_actual", {}).get("rol", "")
    if rol and not sesion.get("csrf"):
        sesion.csrf = secrets.token_hex(32)
    render = web.template.render(str(Path(__file__).parent / "views"))
    return str(render.navegacion(rol, sesion.get("csrf", "")))


def direccion(refugio: bool = False) -> str:
    render = web.template.render(str(Path(__file__).parent / "views"))
    return str(render.direccion(refugio))
