import json
import ssl
import certifi
import logging
import math
import os
import secrets
import time
from collections import deque
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import web
from mvc.modulo1_autenticacion.controllers.comun import csrf_valido

logger = logging.getLogger(__name__)
CONSULTAS = deque()
CERROJO = Lock()


def ubicacion_confirmada(datos: dict) -> dict:
    token = str(datos.get("direccion_token", ""))
    opciones = web.ctx.session.get("direcciones", {})
    resultado = opciones.get(token)
    if not resultado or time.time() - resultado["fecha"] > 3600:
        raise ValueError("Busca tu dirección y selecciona una coincidencia del mapa. La selección dura una hora.")
    if not resultado.get("calle") or not resultado.get("numero"):
        raise ValueError("Elige una dirección con calle y número. Una ciudad o colonia no identifica un domicilio.")
    if datos.get("confirmar_direccion") != "si":
        raise ValueError("Confirma que el punto del mapa corresponde al domicilio.")
    if not resultado.get("precisa", False):
        raise ValueError("Geoapify solo encontró una coincidencia aproximada. Revisa calle, número y ciudad.")
    direccion_usuario = str(datos.get("direccion", "")).strip()
    if not 8 <= len(direccion_usuario) <= 500:
        raise ValueError("Escribe tu dirección completa (entre 8 y 500 caracteres).")
    if direccion_usuario != resultado.get("consulta"):
        raise ValueError("La dirección cambió después de buscarla. Vuelve a consultar el mapa.")
    return {"direccion": direccion_usuario, "place_id": resultado["place_id"],
            "mapa_url": resultado["mapa_url"], "fecha": resultado["fecha"]}



class BuscarDireccion:
    def POST(self) -> str:
        web.header("Content-Type", "application/json; charset=utf-8")
        web.header("Cache-Control", "no-store")
        datos = web.input()
        if not csrf_valido(datos):
            raise web.forbidden()
        if datos.get("consentimiento") != "si":
            return json.dumps({"error": "Autoriza la consulta de la dirección o ubicación con el proveedor de mapas."})
        ahora = time.time()
        if ahora - web.ctx.session.get("ultima_busqueda", 0) < 2:
            return json.dumps({"error": "Espera dos segundos antes de volver a buscar."})
        web.ctx.session.ultima_busqueda = ahora
        clave = os.getenv("GEOAPIFY_API_KEY", "")
        if not clave:
            return json.dumps({"error": "La búsqueda de direcciones aún no está configurada. El equipo debe configurar GEOAPIFY_API_KEY."})
        with CERROJO:
            while CONSULTAS and ahora - CONSULTAS[0] >= 60:
                CONSULTAS.popleft()
            if len(CONSULTAS) >= 30:
                return json.dumps({"error": "Hay muchas consultas de mapas. Intenta dentro de un minuto."})
            CONSULTAS.append(ahora)
        parametros = {"apiKey": clave, "lang": "es", "format": "json", "limit": 5}
        modo = "search"
        if datos.get("lat") is not None:
            try:
                lat, lon = float(datos.lat), float(datos.lon)
                if not math.isfinite(lat) or not math.isfinite(lon) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError()
            except (ValueError, TypeError, AttributeError):
                return json.dumps({"error": "La ubicación recibida no es válida."})
            parametros.update(lat=lat, lon=lon, limit=1)
            modo = "reverse"
        else:
            texto = str(datos.get("texto", "")).strip()
            if not 8 <= len(texto) <= 500:
                return json.dumps({"error": "Escribe calle, número, colonia y ciudad (entre 8 y 500 caracteres)."})
            parametros["text"] = texto
        try:
            peticion = Request("https://api.geoapify.com/v1/geocode/" + modo + "?" + urlencode(parametros), headers={"User-Agent": "AdoPetMyao/1.0"})
            with urlopen(peticion, timeout=10, context=ssl.create_default_context(cafile=certifi.where())) as respuesta:
                contenido = json.load(respuesta)
            if contenido.get("error"):
                return json.dumps({"error": "Geoapify no pudo atender la consulta. Revisa la clave y la cuota."})
            filas = contenido.get("results", [])
            opciones = {}
            for fila in filas[:5]:
                token = secrets.token_urlsafe(24)
                lat, lon = float(fila["lat"]), float(fila["lon"])
                opciones[token] = {
                    "direccion": fila.get("formatted", ""), "lat": lat, "lon": lon,
                    "ciudad": fila.get("city") or fila.get("town") or fila.get("municipality", ""),
                    "calle": fila.get("street", ""), "numero": fila.get("housenumber", ""), "fecha": ahora,
                    "place_id": fila.get("place_id", ""), "consulta": str(datos.get("texto", "")).strip(),
                    "precisa": fila.get("result_type") == "building" and fila.get("rank", {}).get("confidence", 0) >= 0.8,
                    "mapa_url": "https://www.openstreetmap.org/?" + urlencode({"mlat": lat, "mlon": lon}) + "#map=17/" + str(lat) + "/" + str(lon),
                    "embed_url": "https://www.openstreetmap.org/export/embed.html?" + urlencode({"bbox": f"{lon-.003},{lat-.003},{lon+.003},{lat+.003}", "layer": "mapnik", "marker": f"{lat},{lon}"}),
                }
            web.ctx.session.direcciones = opciones
            return json.dumps({"resultados": [dict(valor, token=token) for token, valor in opciones.items()]})
        except Exception as error:
            logger.warning("Error 61 al consultar mapas (%s).", type(error).__name__)
            return json.dumps({"error": "No pudimos consultar el mapa. Intenta de nuevo; no se ha validado la dirección."})
