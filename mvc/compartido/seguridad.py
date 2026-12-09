from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def firmar(identificador: int) -> str:
    if not 0 < identificador <= 9223372036854775807:
        raise ValueError("Identificador fuera de rango.")
    clave = os.getenv("SECRET_KEY")
    if not clave or not clave.strip():
        logger.error("Error 02. Falta SECRET_KEY.")
        raise RuntimeError("Configura SECRET_KEY.")
    valor = str(identificador)
    firma = hmac.new(clave.encode(), valor.encode(), hashlib.sha256).hexdigest()
    return f"{valor}:{firma}"


def verificar(valor: str) -> int | None:
    if not re.fullmatch(r"[1-9][0-9]{0,18}:[0-9a-f]{64}", valor):
        return None
    identificador = int(valor.split(":")[0])
    if identificador > 9223372036854775807:
        return None
    if hmac.compare_digest(firmar(identificador), valor):
        return identificador
    return None


# ── Contraseñas ────────────────────────────────────────────────────────────
# Algoritmo actual: scrypt (memoria intensiva, resistente a GPU/ASIC), con los
# parámetros recomendados por OWASP (N=2^15, r=8, p=3 → 32 MiB por cálculo) y
# sal aleatoria de 16 bytes. Formato: scrypt$N$r$p$sal_hex$hash_hex
# Se siguen aceptando los hashes PBKDF2 antiguos; al iniciar sesión se
# re-cifran con scrypt (ver necesita_rehash).
SCRYPT_N = 2 ** 15
SCRYPT_R = 8
SCRYPT_P = 3
SCRYPT_LONGITUD = 32
SCRYPT_MEMORIA = 64 * 1024 * 1024
ITERACIONES_PBKDF2 = 600000  # mínimo OWASP 2023 para PBKDF2-HMAC-SHA256 (solo hashes heredados)


def _scrypt(password: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=sal, n=n, r=r, p=p,
                          maxmem=SCRYPT_MEMORIA, dklen=SCRYPT_LONGITUD)


def cifrar_password(password: str) -> str:
    """Hash scrypt con sal aleatoria: scrypt$N$r$p$sal$hash."""
    sal = os.urandom(16)
    resumen = _scrypt(password, sal, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${sal.hex()}${resumen.hex()}"


def comprobar_password(password: str, guardado: str) -> bool:
    """Compara en tiempo constante. Acepta scrypt (actual) y pbkdf2_sha256 (heredado)."""
    try:
        partes = str(guardado).split("$")
        if partes[0] == "scrypt" and len(partes) == 6:
            n, r, p = (int(valor) for valor in partes[1:4])
            if not (2 ** 14 <= n <= 2 ** 20 and 1 <= r <= 16 and 1 <= p <= 16):
                return False
            resumen = _scrypt(password, bytes.fromhex(partes[4]), n, r, p)
            return hmac.compare_digest(resumen, bytes.fromhex(partes[5]))
        if partes[0] == "pbkdf2_sha256" and len(partes) == 4:
            iteraciones = int(partes[1])
            if not 100000 <= iteraciones <= 5000000:
                return False
            resumen = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(partes[2]), iteraciones)
            return hmac.compare_digest(resumen.hex(), partes[3])
    except (ValueError, TypeError):
        return False
    return False


def necesita_rehash(guardado: str | None) -> bool:
    """True si el hash no usa el algoritmo y parámetros actuales."""
    if not guardado:
        return True
    return not str(guardado).startswith(f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$")


def password_robusta(password: str) -> bool:
    """Política mínima: 8 a 72 caracteres (límite de bcrypt en Supabase Auth),
    al menos una letra y un número, y no un solo carácter repetido."""
    return (
        8 <= len(password) <= 72
        and any(c.isalpha() for c in password)
        and any(c.isdigit() for c in password)
        and len(set(password)) > 2
    )
