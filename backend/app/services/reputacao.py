"""Reputação, níveis e fidelidade (seção 15)."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Avaliacao, Contrato, Presenca, Usuario
from ..utils import agora

PESOS = {"nota": 0.40, "comparecimento": 0.25, "pontualidade": 0.15, "cancelamentos": 0.10, "experiencia": 0.10}


def nivel_para(reputacao: float, bicos: int) -> str:
    if reputacao >= 90 and bicos >= 20:
        return "Diamante"
    if bicos < 3:
        return "Bronze"  # iniciante: precisa de alguns bicos para subir
    if reputacao >= 75:
        return "Ouro"
    if reputacao >= 60:
        return "Prata"
    return "Bronze"


def calcular(db: Session, u: Usuario) -> dict:
    notas = db.scalars(select(Avaliacao.nota).where(Avaliacao.avaliado_id == u.id)).all()
    contratos = db.scalars(
        select(Contrato).where(
            Contrato.colaborador_id == u.id,
            Contrato.status.in_(("em_andamento", "concluido", "repassado", "falta", "disputa")),
        )
    ).all()
    if not notas and not contratos:
        return {"reputacao": 70.0, "nivel": "Bronze", "componentes": None, "nota_media": None}

    nota_media = sum(notas) / len(notas) if notas else None
    c_nota = (nota_media / 5 * 100) if nota_media else 70.0
    total = max(len(contratos), 1)
    c_comp = max(0.0, 100 - (u.faltas / total) * 300)

    pontuais, com_checkin = 0, 0
    for c in contratos:
        p = c.presencas[0] if c.presencas else None
        if p:
            com_checkin += 1
            if p.checkin_em <= c.inicio_servico + timedelta(minutes=15):
                pontuais += 1
    c_pont = (pontuais / com_checkin * 100) if com_checkin else 100.0
    c_canc = max(0.0, 100 - (u.cancelamentos / (total + u.cancelamentos)) * 200)
    c_exp = min(u.bicos_concluidos / 20, 1) * 100

    comp = {"nota": c_nota, "comparecimento": c_comp, "pontualidade": c_pont, "cancelamentos": c_canc, "experiencia": c_exp}
    rep = round(sum(comp[k] * PESOS[k] for k in PESOS), 1)
    return {
        "reputacao": rep,
        "nivel": nivel_para(rep, u.bicos_concluidos),
        "componentes": {k: round(v, 1) for k, v in comp.items()},
        "nota_media": round(nota_media, 2) if nota_media else None,
    }


def atualizar(db: Session, u: Usuario) -> None:
    r = calcular(db, u)
    u.reputacao = r["reputacao"]
    u.nivel = r["nivel"]


def registrar_falta(db: Session, u: Usuario) -> None:
    u.faltas += 1
    if u.faltas % 3 == 0:
        u.suspenso_ate = agora() + timedelta(days=15)
    atualizar(db, u)


def registrar_conclusao(db: Session, u: Usuario) -> None:
    u.bicos_concluidos += 1
    if u.bicos_concluidos % settings.BICOS_FIDELIDADE == 0:
        u.bicos_sem_taxa += settings.BICOS_SEM_TAXA_GANHOS
    atualizar(db, u)


def nota_media(db: Session, usuario_id: int) -> float | None:
    v = db.scalar(select(func.avg(Avaliacao.nota)).where(Avaliacao.avaliado_id == usuario_id))
    return round(float(v), 2) if v else None


def fila_prioridade(nivel: str) -> int:
    return {"Diamante": 0, "Ouro": 1, "Prata": 2, "Bronze": 3}.get(nivel, 3)
