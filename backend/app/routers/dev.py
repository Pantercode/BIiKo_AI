"""Atalhos de demonstração. Só existem com MODO_DEV=true (nunca em produção)."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import serial
from ..db import get_db
from ..models import Contrato, Usuario
from ..security import usuario_atual
from ..services import contratos
from ..utils import agora

router = APIRouter(prefix="/dev", tags=["demonstração (MODO_DEV)"])


def _contrato(db: Session, cid: int, u: Usuario) -> Contrato:
    c = db.get(Contrato, cid)
    if not c or (u.tipo != "admin" and u.id not in (c.colaborador_id, c.empresa_id)):
        raise HTTPException(404, "Contrato não encontrado.")
    return c


@router.post("/contratos/{cid}/simular-pagamento")
def simular_pagamento(cid: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Faz de conta que o provedor confirmou o Pix (equivale ao webhook)."""
    c = _contrato(db, cid, u)
    if not contratos.confirmar_pagamento(db, c):
        raise HTTPException(400, "Contrato não está aguardando pagamento.")
    db.commit()
    return serial.contrato(c, "empresa" if u.tipo == "empresa" else "colaborador")


@router.post("/contratos/{cid}/comecar-agora")
def comecar_agora(cid: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Traz o serviço para agora, para testar check-in e check-out sem esperar o dia."""
    c = _contrato(db, cid, u)
    inicio = agora() - timedelta(minutes=5)
    horas = c.vaga.horas_por_dia
    novos = []
    for i, d in enumerate(c.detalhe_dias):
        ini = inicio + timedelta(minutes=30 * i)
        novos.append({**d, "inicio": ini.isoformat(), "fim": (ini + timedelta(hours=horas)).isoformat()})
    c.detalhe_dias = novos
    c.inicio_servico = inicio
    c.fim_servico = inicio + timedelta(hours=horas)
    db.commit()
    return serial.contrato(c, "empresa" if u.tipo == "empresa" else "colaborador")
