"""Comprobaciones básicas; la evaluación de las respuestas corresponde al refugio."""
import re


def texto_claro(valor, etiqueta, minimo=2, maximo=1500):
    texto = str(valor).strip()
    letras = [c.casefold() for c in texto if c.isalpha()]
    if not minimo <= len(texto) <= maximo or len(letras) < 2 or len(set(letras)) < 2 or any(ord(c) < 32 and c not in "\n\r\t" for c in texto):
        raise ValueError(f"{etiqueta}: escribe una respuesta clara de {minimo} a {maximo} caracteres; no uses solo números, símbolos o una letra repetida.")
    return texto


def entero_rango(valor, minimo, maximo):
    texto = str(valor).strip()
    return bool(re.fullmatch(r"[0-9]{1,3}", texto)) and minimo <= int(texto) <= maximo
