"""Prazos do Pix e do repasse, comissão, kit e transporte (seções 8 e 14)."""
from datetime import datetime, timedelta
from decimal import Decimal

from ..config import settings
from ..utils import dinheiro
from .dias_uteis import dias_uteis_entre, fim_do_dia, proximo_dia_util, somar_dias_uteis


def prazo_pix(fechado_em: datetime, inicio_servico: datetime) -> datetime:
    """Fim do próximo dia útil, e sempre até 2 horas antes do início do serviço."""
    limite_dia_util = fim_do_dia(proximo_dia_util(fechado_em.date()))
    limite_servico = inicio_servico - timedelta(hours=settings.PIX_HORAS_ANTES)
    return min(limite_dia_util, limite_servico)


def repasse_previsto(pix_pago_em: datetime, fim_servico: datetime) -> datetime:
    """2 dias úteis após o Pix, nunca antes do fim do serviço (o check-out confirmado é checado à parte)."""
    data = fim_do_dia(somar_dias_uteis(pix_pago_em.date(), settings.REPASSE_DIAS_UTEIS))
    return max(data, fim_servico)


def boleto_permitido(hoje: datetime, inicio_servico: datetime) -> bool:
    return dias_uteis_entre(hoje.date(), inicio_servico.date()) >= 3


def transporte_dia(distancia_km: float | None) -> Decimal:
    """Até 15 km: duas passagens. Acima: estimativa de corrida ida e volta, com teto diário."""
    if distancia_km is None or Decimal(str(distancia_km)) <= settings.TRANSPORTE_LIMITE_KM:
        return dinheiro(settings.TARIFA_ONIBUS * 2)
    corrida = settings.CORRIDA_BASE + settings.CORRIDA_POR_KM * Decimal(str(round(distancia_km, 1)))
    return dinheiro(min(corrida * 2, settings.TETO_TRANSPORTE_DIA))


def calcular_valores(
    valor_diarias: Decimal,
    transporte: Decimal = Decimal(0),
    bonus: Decimal = Decimal(0),
    kit_saldo: Decimal = Decimal(0),
    sem_taxa: bool = False,
    comissao_pct: Decimal | None = None,
    fee_mode: str | None = None,
) -> dict:
    pct = Decimal(0) if sem_taxa else (settings.COMISSAO_PCT if comissao_pct is None else comissao_pct)
    modo = fee_mode or settings.FEE_MODE
    comissao = dinheiro(Decimal(valor_diarias) * pct / 100)
    if modo == "acrescida":
        total_empresa = dinheiro(valor_diarias + comissao + transporte + bonus)
        bruto_colab = dinheiro(valor_diarias + transporte + bonus)
    else:
        total_empresa = dinheiro(valor_diarias + transporte + bonus)
        bruto_colab = dinheiro(valor_diarias - comissao + transporte + bonus)
    desconto_kit = dinheiro(min(Decimal(kit_saldo), bruto_colab))
    return {
        "comissao_pct": pct,
        "comissao": comissao,
        "fee_mode": modo,
        "total_empresa": total_empresa,
        "bruto_colaborador": bruto_colab,
        "desconto_kit": desconto_kit,
        "liquido_colaborador": dinheiro(bruto_colab - desconto_kit),
    }
