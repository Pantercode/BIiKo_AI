"""Funções pequenas usadas em todo o backend."""
import math
import re
import secrets
import unicodedata
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from .config import settings

CENTAVO = Decimal("0.01")


def agora() -> datetime:
    """Hora local (Brasília), sem fuso, para gravar e comparar no banco."""
    return datetime.now(ZoneInfo(settings.FUSO)).replace(tzinfo=None, microsecond=0)


def dinheiro(valor) -> Decimal:
    return Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def brl(valor) -> str:
    v = dinheiro(valor)
    inteiro, centavos = f"{v:.2f}".split(".")
    sinal = "-" if inteiro.startswith("-") else ""
    inteiro = inteiro.lstrip("-")
    grupos = []
    while inteiro:
        grupos.insert(0, inteiro[-3:])
        inteiro = inteiro[:-3]
    return f"{sinal}R$ {'.'.join(grupos) or '0'},{centavos}"


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip().lower()


def so_digitos(texto: str | None) -> str:
    return re.sub(r"\D", "", texto or "")


def distancia_m(lat1, lng1, lat2, lng2) -> float | None:
    if None in (lat1, lng1, lat2, lng2):
        return None
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def distancia_km(lat1, lng1, lat2, lng2) -> float | None:
    d = distancia_m(lat1, lng1, lat2, lng2)
    return None if d is None else d / 1000


def codigo_numerico(digitos: int) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(digitos))


def token_url() -> str:
    return secrets.token_urlsafe(24)


def validar_cpf(cpf: str) -> bool:
    c = so_digitos(cpf)
    if len(c) != 11 or c == c[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(c[i]) * (n + 1 - i) for i in range(n))
        dv = (soma * 10) % 11 % 10
        if dv != int(c[n]):
            return False
    return True


def validar_cnpj(cnpj: str) -> bool:
    c = so_digitos(cnpj)
    if len(c) != 14 or c == c[0] * 14:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1
    for pesos, pos in ((pesos1, 12), (pesos2, 13)):
        soma = sum(int(c[i]) * pesos[i] for i in range(pos))
        resto = soma % 11
        dv = 0 if resto < 2 else 11 - resto
        if dv != int(c[pos]):
            return False
    return True
