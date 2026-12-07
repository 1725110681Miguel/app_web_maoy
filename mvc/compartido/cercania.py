import math
import re


def ordenar_cercania(mascotas: list, lat: str, lon: str):
    try:
        origen = float(lat), float(lon)
        if not all(math.isfinite(v) for v in origen) or not (-90 <= origen[0] <= 90 and -180 <= origen[1] <= 180):
            return None
    except (ValueError, TypeError):
        return None
    for mascota in mascotas:
        mascota["distancia_km"] = None
        direccion = (mascota.get("usuarios") or {}).get("direccion", "") or ""
        coincidencia = re.search(r"mlat=([-0-9.]+)&mlon=([-0-9.]+)", direccion)
        if coincidencia:
            try:
                lat2, lon2 = map(float, coincidencia.groups())
                if not (-90 <= lat2 <= 90 and -180 <= lon2 <= 180):
                    continue
                a, b = map(math.radians, origen)
                c, d = map(math.radians, (lat2, lon2))
                h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
                mascota["distancia_km"] = round(6371 * 2 * math.asin(math.sqrt(min(1, h))), 1)
            except ValueError:
                pass
    mascotas.sort(key=lambda m: m["distancia_km"] if m["distancia_km"] is not None else math.inf)
    return origen
