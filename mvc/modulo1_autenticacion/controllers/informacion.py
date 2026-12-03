from .comun import render


class Informacion:
    def GET(self, pagina: str) -> str:
        return str(render.informacion(pagina))
