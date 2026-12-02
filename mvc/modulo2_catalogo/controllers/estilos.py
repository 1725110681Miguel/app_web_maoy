from pathlib import Path

import web

CSS_PATH = Path(__file__).resolve().parents[3] / "static" / "css" / "estilos.css"


class EstilosCatalogo:
    def GET(self) -> str:
        web.header("Content-Type", "text/css; charset=utf-8")
        return CSS_PATH.read_text(encoding="utf-8")