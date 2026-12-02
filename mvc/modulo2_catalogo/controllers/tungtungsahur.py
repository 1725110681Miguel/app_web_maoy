import logging
from pathlib import Path

import web

logger = logging.getLogger(__name__)
render = web.template.render(str(Path(__file__).resolve().parents[1] / "views"))
ARCHIVO_TEXTO = Path(__file__).resolve().parents[3] / "tungtung sahur.py"


class Tungtungsahur:
    def GET(self):
        logger.info("Acceso al easter egg Tung Tung Sahur")
        texto = ARCHIVO_TEXTO.read_text(encoding="utf-8")
        web.header("Content-Type", "text/html; charset=utf-8")
        web.header("Cache-Control", "no-store")
        return render.tungtungsahur(texto)
