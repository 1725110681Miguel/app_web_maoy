from __future__ import annotations

import logging
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client

logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

_cliente: Client | None = None
_candado = threading.Lock()


def _credenciales() -> tuple[str, str]:
    url = os.environ.get("SUPABASE_URL", "").strip()
    clave = os.environ.get("SUPABASE_KEY", "").strip()
    if not url or not clave:
        raise ValueError("La configuración de Supabase está incompleta.")
    return url, clave


def obtener_cliente() -> Client:
    """Cliente de Supabase (service_role) compartido por toda la aplicación.

    Antes se creaba un cliente nuevo en cada consulta, lo que abría una
    conexión HTTPS (TLS) distinta cada vez. Reutilizarlo mantiene la conexión
    abierta y reduce mucho el tiempo de carga de cada página.
    """
    global _cliente
    if _cliente is not None:
        return _cliente
    with _candado:
        if _cliente is None:
            try:
                _cliente = create_client(*_credenciales())
            except Exception as error:
                logger.error("Error 01 al preparar el cliente de Supabase (%s).", type(error).__name__)
                raise RuntimeError("Revisa SUPABASE_URL y SUPABASE_KEY.") from None
    return _cliente


def cliente_aislado() -> Client:
    """Cliente nuevo y desechable para operaciones que cambian el estado
    interno del SDK (p. ej. sign_in_with_password cambia su encabezado de
    autorización); así nunca se contamina el cliente compartido."""
    try:
        return create_client(*_credenciales())
    except Exception as error:
        logger.error("Error 01 al preparar el cliente de Supabase (%s).", type(error).__name__)
        raise RuntimeError("Revisa SUPABASE_URL y SUPABASE_KEY.") from None
