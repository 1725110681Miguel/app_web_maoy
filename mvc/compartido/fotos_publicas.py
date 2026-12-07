import logging
from pathlib import Path
from urllib.parse import quote
from mvc.compartido.conexion import obtener_cliente

logger = logging.getLogger(__name__)
BUCKET = "mascotas-publicas"


def foto_url(nombre: str) -> str:
    nombre = Path(str(nombre)).name
    ruta = Path(__file__).resolve().parents[2] / "static/fotos/mascotas" / nombre
    if ruta.is_file():
        return "/static/fotos/mascotas/" + quote(nombre)
    return obtener_cliente().storage.from_(BUCKET).get_public_url(nombre)


def compartir_foto(nombre: str, ruta: Path) -> None:
    obtener_cliente().storage.from_(BUCKET).upload(nombre, ruta.read_bytes(), {"content-type": "image/jpeg", "upsert": "true"})
