"""Ciclo de vida do contrato: nasce com prazo do Pix, é confirmado pelo Pix, tem presença, repasse ou cancelamento."""
import logging
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Assinatura, Bonus, Contrato, Usuario, Vaga
from ..utils import agora, brl, codigo_numerico, dinheiro, distancia_km
from . import adicionais, financeiro, reputacao
from .notifications import notificar
from .seguro import apolice_para

log = logging.getLogger("bikoai.contratos")
ATIVOS = ("aguardando_pix", "confirmado", "em_andamento", "concluido", "repassado", "disputa")


def simular(vaga: Vaga, colaborador: Usuario | None, diaria: Decimal) -> dict:
    calc = adicionais.calcular(Decimal(diaria), vaga.data_inicio, vaga.dias, vaga.hora_inicio, vaga.horas_por_dia)
    dist = distancia_km(colaborador.lat, colaborador.lng, vaga.lat, vaga.lng) if colaborador else None
    transporte = dinheiro(financeiro.transporte_dia(dist) * vaga.dias)
    sem_taxa = bool(colaborador and colaborador.bicos_sem_taxa > 0)
    kit = colaborador.kit_saldo if colaborador else Decimal(0)
    vals = financeiro.calcular_valores(calc["total_diarias"], transporte, Decimal(0), kit, sem_taxa)
    return {**calc, "transporte": transporte, "distancia_km": dist, "sem_taxa": sem_taxa, **vals}


def ocupadas(db: Session, vaga_id: int) -> int:
    return db.scalar(select(func.count(Contrato.id)).where(Contrato.vaga_id == vaga_id, Contrato.status.in_(ATIVOS))) or 0


def criar(db: Session, vaga: Vaga, colaborador: Usuario, diaria: Decimal, proposta_id: int | None = None) -> Contrato:
    if vaga.status != "aberta":
        raise ValueError("Esta vaga não está mais aberta.")
    if ocupadas(db, vaga.id) >= vaga.pessoas:
        raise ValueError("Todas as vagas já foram preenchidas.")
    ja = db.scalar(
        select(Contrato.id).where(Contrato.vaga_id == vaga.id, Contrato.colaborador_id == colaborador.id, Contrato.status.in_(ATIVOS))
    )
    if ja:
        raise ValueError("Este colaborador já está contratado nesta vaga.")

    s = simular(vaga, colaborador, diaria)
    hoje = agora()
    if s["inicio"] - timedelta(hours=settings.PIX_HORAS_ANTES) <= hoje:
        raise ValueError("Não há tempo para o Pix antes do início do serviço (mínimo de 2 horas).")
    if s["sem_taxa"]:
        colaborador.bicos_sem_taxa -= 1
    c = Contrato(
        vaga_id=vaga.id,
        proposta_id=proposta_id,
        colaborador_id=colaborador.id,
        empresa_id=vaga.empresa_id,
        diaria=dinheiro(diaria),
        dias=vaga.dias,
        detalhe_dias=s["dias"],
        valor_diarias=s["total_diarias"],
        adicionais=s["adicionais"],
        transporte=s["transporte"],
        comissao_pct=s["comissao_pct"],
        comissao=s["comissao"],
        fee_mode=s["fee_mode"],
        sem_taxa=s["sem_taxa"],
        total_empresa=s["total_empresa"],
        liquido_colaborador=s["liquido_colaborador"],
        desconto_kit=s["desconto_kit"],
        inicio_servico=s["inicio"],
        fim_servico=s["fim"],
        prazo_pix=financeiro.prazo_pix(hoje, s["inicio"]),
        codigo_inicio=codigo_numerico(4) if vaga.atendimento_em_casa else None,
        criado_em=hoje,
    )
    db.add(c)
    db.flush()
    c.seguro_apolice = apolice_para(c)
    if ocupadas(db, vaga.id) >= vaga.pessoas:
        vaga.status = "preenchida"

    notificar(
        db,
        colaborador,
        "Você foi contratado!",
        f"{vaga.titulo} em {vaga.data_inicio.strftime('%d/%m')}. Assim que a empresa pagar o Pix, seu bico é confirmado. "
        "Não vá antes da confirmação.",
        dados={"contrato_id": c.id},
    )
    notificar(
        db,
        db.get(Usuario, vaga.empresa_id),
        "Contratação feita: falta o pagamento",
        f"Pague {brl(c.total_empresa)} até {c.prazo_pix.strftime('%d/%m às %H:%M')}. Sem pagamento no prazo, a contratação é cancelada.",
        dados={"contrato_id": c.id, "link": f"{settings.WEB_URL}/contratos"},
    )
    return c


def recalcular_bonus(db: Session, c: Contrato) -> None:
    c.bonus_total = dinheiro(sum((b.valor for b in db.scalars(select(Bonus).where(Bonus.contrato_id == c.id))), Decimal(0)))


def confirmar_pagamento(db: Session, c: Contrato, quando: datetime | None = None) -> bool:
    if c.status != "aguardando_pix":
        return False
    quando = quando or agora()
    c.pix_pago_em = quando
    c.status = "confirmado"
    c.repasse_previsto = financeiro.repasse_previsto(quando, c.fim_servico)
    notificar(
        db,
        c.colaborador,
        "Bico confirmado: pode ir!",
        f"A empresa pagou. {c.vaga.titulo} em {c.inicio_servico.strftime('%d/%m às %H:%M')}. "
        f"Chegue 15 min antes e faça o check-in no local. Você recebe até {c.repasse_previsto.strftime('%d/%m')}.",
        dados={"contrato_id": c.id},
    )
    return True


def devolver_taxa_fidelidade(c: Contrato) -> None:
    if c.sem_taxa:
        c.colaborador.bicos_sem_taxa += 1


def cancelar(db: Session, c: Contrato, motivo: str) -> None:
    pago = c.pix_pago_em is not None
    c.status = "cancelado"
    c.motivo_cancelamento = motivo
    devolver_taxa_fidelidade(c)
    if c.vaga.status == "preenchida":
        c.vaga.status = "aberta"
    notificar(db, c.colaborador, "Bico cancelado: não vá", f"{c.vaga.titulo}: {motivo}", dados={"contrato_id": c.id})
    notificar(
        db,
        c.empresa,
        "Contratação cancelada",
        f"Contrato #{c.id}: {motivo}" + (" O valor pago será estornado." if pago else ""),
        dados={"contrato_id": c.id},
    )


def saidas_confirmadas(db: Session, c: Contrato) -> bool:
    assin = db.scalars(select(Assinatura).where(Assinatura.contrato_id == c.id, Assinatura.momento == "saida")).all()
    return len(assin) >= c.dias and all(a.status in ("confirmada", "automatica") for a in assin)


def pode_repassar(db: Session, c: Contrato, antecipado: bool = False) -> bool:
    if c.status != "concluido" or c.pix_pago_em is None:
        return False
    if antecipado:
        return True
    return saidas_confirmadas(db, c) and c.repasse_previsto is not None and agora() >= c.repasse_previsto


def liberar_repasse(db: Session, c: Contrato) -> None:
    colab = c.colaborador
    recalcular_bonus(db, c)
    vals = financeiro.calcular_valores(
        c.valor_diarias, c.transporte, c.bonus_total, colab.kit_saldo, c.sem_taxa, c.comissao_pct, c.fee_mode
    )
    colab.kit_saldo = dinheiro(Decimal(colab.kit_saldo) - vals["desconto_kit"])
    c.desconto_kit = vals["desconto_kit"]
    c.liquido_colaborador = vals["liquido_colaborador"]
    c.status = "repassado"
    c.repasse_feito_em = agora()
    for b in db.scalars(select(Bonus).where(Bonus.contrato_id == c.id)):
        b.pago = True
    log.info("Repasse de %s para a chave Pix %s (contrato %s)", c.liquido_colaborador, colab.chave_pix, c.id)
    reputacao.registrar_conclusao(db, colab)
    kit_txt = f" (já descontados {brl(c.desconto_kit)} do kit)" if c.desconto_kit > 0 else ""
    notificar(db, colab, "Pix enviado!", f"Você recebeu {brl(c.liquido_colaborador)} do bico #{c.id}{kit_txt}.", dados={"contrato_id": c.id})


def registrar_falta(db: Session, c: Contrato) -> None:
    c.status = "falta"
    c.motivo_cancelamento = "Colaborador não fez check-in até 2 horas após o início."
    devolver_taxa_fidelidade(c)
    reputacao.registrar_falta(db, c.colaborador)
    notificar(db, c.empresa, "Falta registrada", f"Contrato #{c.id}: o colaborador não compareceu. O valor será reembolsado.", dados={"contrato_id": c.id})
    notificar(db, c.colaborador, "Falta registrada", "Você não fez check-in no bico. A falta entra na sua reputação; 3 faltas suspendem a conta por 15 dias.", dados={"contrato_id": c.id})
