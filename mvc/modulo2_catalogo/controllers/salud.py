from mvc.compartido.validaciones import texto_claro
from mvc.compartido.archivos import VACUNAS, borrar_imagen, guardar_imagen


def datos_cuidado(datos: dict) -> dict:
    esterilizacion = str(datos.get("esterilizacion", ""))
    convivencia = str(datos.get("convivencia", "")).strip()
    necesidades = str(datos.get("necesidades", "")).strip()
    if esterilizacion not in ("Sí", "No", "Por confirmar"):
        raise ValueError("Indica si la mascota está esterilizada.")
    if not convivencia or not necesidades or max(len(convivencia), len(necesidades)) > 1500:
        raise ValueError("Describe la convivencia y los cuidados necesarios (máximo 1500 caracteres por respuesta).")
    texto_claro(convivencia, "Convivencia")
    texto_claro(necesidades, "Cuidados necesarios")
    return {"esterilizacion": esterilizacion, "convivencia": convivencia, "necesidades": necesidades}


def fotos_vacunas(datos: dict) -> list[str]:
    archivos = [a for a in datos.get("fotos_vacunas", []) if getattr(a, "filename", "")]
    if len(archivos) > 3:
        raise ValueError("Puedes adjuntar hasta tres fotos de vacunas.")
    nombres = []
    try:
        for archivo in archivos:
            nombres.append(guardar_imagen(archivo, VACUNAS))
    except ValueError:
        for nombre in nombres:
            borrar_imagen(nombre, VACUNAS)
        raise
    return nombres
