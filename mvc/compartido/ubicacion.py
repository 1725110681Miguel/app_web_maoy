import json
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
        raise ValueError("Google Maps solo encontró una coincidencia aproximada. Revisa calle, número y ciudad.")
    direccion_usuario = str(datos.get("direccion", "")).strip()
    if not 8 <= len(direccion_usuario) <= 500:
        raise ValueError("Escribe tu dirección completa (entre 8 y 500 caracteres).")
    if direccion_usuario != resultado.get("consulta"):
        raise ValueError("La dirección cambió después de buscarla. Vuelve a consultar el mapa.")
    return {"direccion": direccion_usuario, "place_id": resultado["place_id"],
            "mapa_url": "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": direccion_usuario, "query_place_id": resultado["place_id"]}),
            "fecha": resultado["fecha"]}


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
        clave = os.getenv("GOOGLE_MAPS_API_KEY", "")
        if not clave:
            return json.dumps({"error": "La búsqueda de direcciones aún no está configurada. El equipo debe configurar GOOGLE_MAPS_API_KEY."})
        with CERROJO:
            while CONSULTAS and ahora - CONSULTAS[0] >= 60:
                CONSULTAS.popleft()
            if len(CONSULTAS) >= 30:
                return json.dumps({"error": "Hay muchas consultas de mapas. Intenta dentro de un minuto."})
            CONSULTAS.append(ahora)
        parametros = {"key": clave, "language": "es", "region": "mx"}
        if datos.get("lat") is not None:
            try:
                lat, lon = float(datos.lat), float(datos.lon)
                if not math.isfinite(lat) or not math.isfinite(lon) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError()
            except (ValueError, TypeError, AttributeError):
                return json.dumps({"error": "La ubicación recibida no es válida."})
            parametros["latlng"] = str(lat) + "," + str(lon)
        else:
            texto = str(datos.get("texto", "")).strip()
            if not 8 <= len(texto) <= 500:
                return json.dumps({"error": "Escribe calle, número, colonia y ciudad (entre 8 y 500 caracteres)."})
            parametros["address"] = texto
        try:
            peticion = Request("https://maps.googleapis.com/maps/api/geocode/json?" + urlencode(parametros), headers={"User-Agent": "AdoPetMyao/1.0"})
            with urlopen(peticion, timeout=10) as respuesta:
                contenido = json.load(respuesta)
            if contenido.get("status") not in ("OK", "ZERO_RESULTS"):
                logger.warning("Error 62: Google Maps respondió %s.", contenido.get("status"))
                return json.dumps({"error": "Google Maps no pudo atender la consulta. Revisa la clave, la API habilitada y su cuota, o intenta más tarde."})
            filas = contenido.get("results", [])
            opciones = {}
            for fila in filas[:5]:
                token = secrets.token_urlsafe(24)
                componentes = {tipo: c["long_name"] for c in fila.get("address_components", []) for tipo in c["types"]}
                punto = fila["geometry"]["location"]
                mapa_url = "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": str(punto["lat"]) + "," + str(punto["lng"]), "query_place_id": fila["place_id"]})
                embed = os.getenv("GOOGLE_MAPS_EMBED_KEY", "")
                opciones[token] = {
                    "direccion": fila.get("formatted_address", ""), "lat": punto["lat"], "lon": punto["lng"],
                    "ciudad": componentes.get("locality") or componentes.get("administrative_area_level_2", ""),
                    "calle": componentes.get("route", ""), "numero": componentes.get("street_number", ""), "fecha": ahora,
                    "place_id": fila["place_id"], "mapa_url": mapa_url, "consulta": str(datos.get("texto", "")).strip(),
                    "precisa": not fila.get("partial_match", False) and fila["geometry"].get("location_type") in ("ROOFTOP", "RANGE_INTERPOLATED"),
                    "embed_url": "https://www.google.com/maps/embed/v1/place?" + urlencode({"key": embed, "q": "place_id:" + fila["place_id"]}) if embed else "",
                }
            web.ctx.session.direcciones = opciones
            return json.dumps({"resultados": [dict(valor, token=token) for token, valor in opciones.items()]})
        except Exception as error:
            logger.warning("Error 61 al consultar mapas (%s).", type(error).__name__)
            return json.dumps({"error": "No pudimos consultar el mapa. Intenta de nuevo; no se ha validado la dirección."})
