from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import serial
from ..db import get_db
from ..models import Proposta, Usuario, Vaga
from ..schemas import Contraproposta, PropostaNova
from ..security import colaborador, usuario_atual
from ..services import contratos, negotiation, seguranca
from ..services.negotiation import NegociacaoErro
from ..services.notifications import notificar
from ..utils import agora, brl

router = APIRouter(prefix="/propostas", tags=["propostas"])


def _papel(p: Proposta, u: Usuario) -> str:
    if u.tipo == "colaborador" and p.colaborador_id == u.id:
        return "colaborador"
    if u.tipo == "empresa" and p.vaga.empresa_id == u.id:
        return "empresa"
    raise HTTPException(403, "Esta negociação não é sua.")


def _fechar(db: Session, p: Proposta):
    try:
        c = contratos.criar(db, p.vaga, p.colaborador, p.valor_atual, proposta_id=p.id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if p.vaga.status != "aberta":
        for outra in db.scalars(select(Proposta).where(Proposta.vaga_id == p.vaga_id, Proposta.status == "aberta", Proposta.id != p.id)):
            outra.status = "recusada"
            notificar(db, outra.colaborador, "Vaga preenchida", f"{p.vaga.titulo} já foi preenchida. Veja outros bicos perto de você.")
    return c


@router.post("")
def candidatar(dados: PropostaNova, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    v = db.get(Vaga, dados.vaga_id)
    if not v or v.status != "aberta":
        raise HTTPException(404, "Esta vaga não está mais aberta.")
    st = seguranca.status(db, u)
    if not st["pode_candidatar"]:
        raise HTTPException(403, "Antes do 1º bico: aceite o termo, faça os 3 treinamentos, peça o kit e cadastre sua chave Pix.")
    if db.scalar(select(Proposta.id).where(Proposta.vaga_id == v.id, Proposta.colaborador_id == u.id, Proposta.status.in_(("aberta", "aceita")))):
        raise HTTPException(409, "Você já se candidatou a esta vaga.")
    valor = dados.valor if dados.valor is not None else v.diaria
    try:
        p = negotiation.nova_proposta(v, u.id, valor, dados.justificativa, agora())
    except NegociacaoErro as e:
        raise HTTPException(422, str(e))
    db.add(p)
    db.flush()
    p.vaga = v
    p.colaborador = u
    contrato = None
    if v.modo_preco == "fixo":
        # Preço fixo: sem negociação, quem aceita primeiro fica com o bico.
        p.status = "aceita"
        contrato = _fechar(db, p)
    else:
        dif = valor - v.diaria
        extra = f" ({'+' if dif > 0 else ''}{brl(dif)} do anunciado)" if dif else ""
        notificar(
            db,
            v.empresa,
            "Novo candidato",
            f"{v.titulo}: proposta de {brl(valor)}/dia{extra}." + (f' Motivo: "{dados.justificativa}"' if dados.justificativa else ""),
            dados={"vaga_id": v.id},
            canais=("app", "email"),
        )
    db.commit()
    return {"proposta": serial.proposta(p, "colaborador"), "contrato": serial.contrato(contrato, "colaborador") if contrato else None}


@router.get("/minhas")
def minhas(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    ps = db.scalars(select(Proposta).where(Proposta.colaborador_id == u.id).order_by(Proposta.id.desc())).all()
    agora_ = agora()
    for p in ps:
        if negotiation.expirada(p, agora_):
            p.status = "expirada"
    db.commit()
    return [serial.proposta(p, "colaborador") for p in ps]


@router.post("/{pid}/contraproposta")
def contrapropor(pid: int, dados: Contraproposta, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    p = db.get(Proposta, pid)
    if not p:
        raise HTTPException(404, "Proposta não encontrada.")
    papel = _papel(p, u)
    try:
        negotiation.contrapropor(p, papel, dados.valor, dados.justificativa, agora())
    except NegociacaoErro as e:
        db.commit()
        raise HTTPException(422, str(e))
    outro = p.colaborador if papel == "empresa" else p.vaga.empresa
    notificar(db, outro, "Nova contraproposta", f"{p.vaga.titulo}: {brl(dados.valor)}/dia. Você tem 24 horas para responder.", dados={"proposta_id": p.id})
    db.commit()
    return serial.proposta(p, papel)


@router.post("/{pid}/aceitar")
def aceitar(pid: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    p = db.get(Proposta, pid)
    if not p:
        raise HTTPException(404, "Proposta não encontrada.")
    papel = _papel(p, u)
    try:
        negotiation.aceitar(p, papel, agora())
    except NegociacaoErro as e:
        db.commit()
        raise HTTPException(422, str(e))
    c = _fechar(db, p)
    db.commit()
    return {"proposta": serial.proposta(p, papel), "contrato": serial.contrato(c, papel)}


@router.post("/{pid}/recusar")
def recusar(pid: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    p = db.get(Proposta, pid)
    if not p:
        raise HTTPException(404, "Proposta não encontrada.")
    papel = _papel(p, u)
    try:
        negotiation.recusar(p, papel, agora())
    except NegociacaoErro as e:
        raise HTTPException(422, str(e))
    outro = p.colaborador if papel == "empresa" else p.vaga.empresa
    notificar(db, outro, "Proposta recusada", f"{p.vaga.titulo}: a outra parte recusou a proposta.", dados={"proposta_id": p.id}, canais=("app",))
    db.commit()
    return serial.proposta(p, papel)
