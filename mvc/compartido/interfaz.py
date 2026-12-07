from pathlib import Path
import web
import secrets


def navegacion() -> str:
    sesion = getattr(web.ctx, "session", {})
    rol = getattr(web.ctx, "usuario_actual", {}).get("rol", "")
    if rol and not sesion.get("csrf"):
        sesion.csrf = secrets.token_hex(32)
    render = web.template.render(str(Path(__file__).parent / "views"))
    pendientes = 0
    usuario = getattr(web.ctx, "usuario_actual", {})
    if rol == "Adoptante" and usuario.get("id_usuario"):
        from mvc.modulo4_seguimiento.models.seguimientos import adopciones_adoptante
        try:
            pendientes = sum(a["atrasado"] for a in adopciones_adoptante(usuario["id_usuario"]))
        except Exception:
            import logging
            logging.getLogger(__name__).warning("No se pudieron consultar los recordatorios de salud.")
    return str(render.navegacion(rol, sesion.get("csrf", ""), pendientes))


def direccion(refugio: bool = False) -> str:
    render = web.template.render(str(Path(__file__).parent / "views"))
    return str(render.direccion(refugio))
