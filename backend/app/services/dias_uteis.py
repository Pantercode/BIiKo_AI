"""Calendário de dias úteis: sem sábados, domingos, feriados nacionais e locais (seção 8)."""
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from ..config import settings

FIXOS_NACIONAIS = [(1, 1), (21, 4), (1, 5), (7, 9), (12, 10), (2, 11), (15, 11), (20, 11), (25, 12)]


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher)."""
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


@lru_cache(maxsize=64)
def _feriados(ano: int, locais: tuple) -> dict[date, str]:
    p = pascoa(ano)
    f = {date(ano, m, d): "Feriado nacional" for d, m in FIXOS_NACIONAIS}
    f[p - timedelta(days=48)] = "Carnaval"
    f[p - timedelta(days=47)] = "Carnaval"
    f[p - timedelta(days=2)] = "Sexta-feira Santa"
    f[p + timedelta(days=60)] = "Corpus Christi"
    for d, m in locais:
        f[date(ano, m, d)] = "Feriado local"
    return f


def feriados(ano: int) -> dict[date, str]:
    return _feriados(ano, tuple(settings.feriados_locais))


def eh_feriado(d: date) -> bool:
    return d in feriados(d.year)


def eh_dia_util(d: date) -> bool:
    return d.weekday() < 5 and not eh_feriado(d)


def proximo_dia_util(d: date) -> date:
    """Primeiro dia útil DEPOIS de d."""
    d = d + timedelta(days=1)
    while not eh_dia_util(d):
        d += timedelta(days=1)
    return d


def somar_dias_uteis(d: date, n: int) -> date:
    for _ in range(n):
        d = proximo_dia_util(d)
    return d


def dias_uteis_entre(inicio: date, fim: date) -> int:
    """Quantos dias úteis existem depois de 'inicio' até 'fim' (inclusive)."""
    n, d = 0, inicio
    while d < fim:
        d += timedelta(days=1)
        if eh_dia_util(d):
            n += 1
    return n


def fim_do_dia(d: date) -> datetime:
    return datetime.combine(d, time(23, 59))


def domingo_da_semana(d: date) -> date:
    return d + timedelta(days=6 - d.weekday())
