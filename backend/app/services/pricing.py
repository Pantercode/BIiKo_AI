"""Preço justo: mediana dos contratos fechados por profissão e cidade (seção 19)."""
from decimal import Decimal
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Contrato, Ocupacao, Vaga
from ..utils import dinheiro

BASE_POR_NIVEL = {"ajudante": Decimal("130"), "profissional": Decimal("220"), "especialista": Decimal("450")}
STATUS_FECHADOS = ("confirmado", "em_andamento", "concluido", "repassado")


def _arredondar_10(v: Decimal) -> Decimal:
    return (Decimal(v) / 10).quantize(Decimal("1")) * 10


def preco_sugerido(db: Session, ocupacao: Ocupacao, cidade: str | None = None, urgente: bool = False) -> dict:
    q = (
        select(Contrato.diaria)
        .join(Vaga, Vaga.id == Contrato.vaga_id)
        .where(Vaga.ocupacao_codigo == ocupacao.codigo, Contrato.status.in_(STATUS_FECHADOS))
    )
    valores = [Decimal(v) for v in db.scalars(q.where(Vaga.cidade == cidade) if cidade else q).all()]
    fonte = "contratos da cidade" if valores else None
    if not valores and cidade:
        valores = [Decimal(v) for v in db.scalars(q).all()]
        fonte = "contratos de todas as cidades" if valores else None
    if len(valores) >= 3:
        base = Decimal(median(valores))
    else:
        base = BASE_POR_NIVEL.get(ocupacao.nivel, Decimal("150"))
        fonte = "referência do nível"
    if urgente:
        base *= Decimal("1.15")
    sugerido = _arredondar_10(base)
    return {
        "sugerido": dinheiro(sugerido),
        "minimo": dinheiro(_arredondar_10(sugerido * Decimal("0.8"))),
        "maximo": dinheiro(_arredondar_10(sugerido * Decimal("1.4"))),
        "amostras": len(valores),
        "fonte": fonte,
        "negociavel": ocupacao.negociavel,
    }
