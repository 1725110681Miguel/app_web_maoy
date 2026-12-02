import hmac
import logging
from pathlib import Path

import web

logger = logging.getLogger(__name__)
render = web.template.render(str(Path(__file__).resolve().parents[1] / "views"))
ARCHIVO_TEXTO = Path(__file__).resolve().parents[3] / "tungtung sahur.py"
# Valor fijo derivado de la secuencia Konami (↑↑↓↓←→←→BA).
CLAVE = "uuddlrlrba"


def _clave_valida(recibido: str) -> bool:
    esperado = CLAVE.encode("utf-8")
    valor = recibido.encode("utf-8")
    if len(valor) != len(esperado):
        return False
    return hmac.compare_digest(valor, esperado)


class Tungtungsahur:
    def GET(self):
        raise web.notfound()

    def POST(self):
        datos = web.input(clave="")
        recibido = str(datos.clave or "")
        if not _clave_valida(recibido):
            raise web.notfound()
        logger.info("Acceso al easter egg Tung Tung Sahur")
        texto = ARCHIVO_TEXTO.read_text(encoding="utf-8")
        web.header("Content-Type", "text/html; charset=utf-8")
        web.header("Cache-Control", "no-store")
        return render.tungtungsahur(texto)
