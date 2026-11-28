"""Adicionais noturno, sábado, domingo e feriado (seção 13)."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from ..config import settings
from ..utils import dinheiro
from .dias_uteis import eh_feriado


def _hora(texto: str) -> time:
    h, m = texto.split(":")
    return time(int(h), int(m))


def minutos_noturnos(inicio: datetime, fim: datetime) -> int:
    """Minutos entre 22h e 5h dentro do intervalo [inicio, fim)."""
    total = 0
    d = inicio.date() - timedelta(days=1)
    while d <= fim.date():
        janela_ini = datetime.combine(d, time(22, 0))
        janela_fim = datetime.combine(d + timedelta(days=1), time(5, 0))
        ini, f = max(inicio, janela_ini), min(fim, janela_fim)
        if f > ini:
            total += int((f - ini).total_seconds() // 60)
        d += timedelta(days=1)
    return total


def pct_do_dia(d: date) -> tuple[Decimal, str | None]:
    """O maior entre sábado, domingo e feriado."""
    opcoes = [(Decimal("0"), None)]
    if d.weekday() == 5:
        opcoes.append((settings.ADICIONAL_SABADO, "sábado"))
    if d.weekday() == 6:
        opcoes.append((settings.ADICIONAL_DOMINGO, "domingo"))
    if eh_feriado(d):
        opcoes.append((settings.ADICIONAL_FERIADO, "feriado"))
    return max(opcoes, key=lambda x: x[0])


def valor_dia(diaria: Decimal, d: date, hora_inicio: str, horas: int) -> dict:
    diaria = Decimal(diaria)
    inicio = datetime.combine(d, _hora(hora_inicio))
    fim = inicio + timedelta(hours=horas)
    pct_dia, nome_dia = pct_do_dia(d)
    horas_noturnas = Decimal(minutos_noturnos(inicio, fim)) / Decimal(60)
    pct_noturno = (horas_noturnas / Decimal(horas)) * settings.ADICIONAL_NOTURNO if horas else Decimal(0)
    adicional = diaria * pct_dia / 100 + diaria * pct_noturno / 100
    partes = []
    if nome_dia:
        partes.append(f"{nome_dia} +{pct_dia:g}%")
    if pct_noturno > 0:
        partes.append(f"noturno +{pct_noturno.quantize(Decimal('1')):g}%")
    return {
        "data": d.isoformat(),
        "inicio": inicio.isoformat(),
        "fim": fim.isoformat(),
        "base": str(dinheiro(diaria)),
        "adicional": str(dinheiro(adicional)),
        "valor": str(dinheiro(diaria + adicional)),
        "descricao": ", ".join(partes),
    }


def calcular(diaria: Decimal, data_inicio: date, dias: int, hora_inicio: str, horas: int) -> dict:
    detalhe = [valor_dia(diaria, data_inicio + timedelta(days=i), hora_inicio, horas) for i in range(dias)]
    total = sum((Decimal(x["valor"]) for x in detalhe), Decimal(0))
    adic = sum((Decimal(x["adicional"]) for x in detalhe), Decimal(0))
    return {
        "dias": detalhe,
        "total_diarias": dinheiro(total),
        "adicionais": dinheiro(adic),
        "inicio": datetime.fromisoformat(detalhe[0]["inicio"]),
        "fim": datetime.fromisoformat(detalhe[-1]["fim"]),
        "resumo": " · ".join(
            f"{date.fromisoformat(x['data']).strftime('%d/%m')}: {x['descricao']}" for x in detalhe if x["descricao"]
        ),
    }
