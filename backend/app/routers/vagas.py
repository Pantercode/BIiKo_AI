from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import serial
from ..db import get_db
from ..models import Contrato, Ocupacao, Proposta, Usuario, Vaga
from ..schemas import VagaNova
from ..security import empresa, usuario_atual
from ..services import adicionais, contratos, match
from ..utils import agora, distancia_km

router = APIRouter(prefix="/vagas", tags=["vagas"])


@router.post("")
def publicar(dados: VagaNova, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    oc = db.get(Ocupacao, dados.ocupacao_codigo)
    if not oc or not oc.ativo:
        raise HTTPException(404, "Profissão não encontrada ou não permitida.")
    if dados.data_inicio < agora().date():
        raise HTTPException(422, "A data precisa ser hoje ou depois.")
    if Decimal(dados.diaria) % 1 != 0:
        raise HTTPException(422, "Use uma diária em reais inteiros.")
    v = Vaga(
        **dados.model_dump(exclude={"titulo", "lat", "lng", "endereco"}),
        titulo=(dados.titulo or oc.nome).strip(),
        empresa_id=u.id,
        modo_preco="negociavel" if oc.negociavel else "fixo",
        lat=dados.lat if dados.lat is not None else u.lat,
        lng=dados.lng if dados.lng is not None else u.lng,
        endereco=dados.endereco or (f"{u.endereco or ''}, {u.numero or ''}".strip(", ") or None),
    )
    db.add(v)
    db.flush()
    avisados = match.avisar_boas_oportunidades(db, v)
    db.commit()
    return serial.vaga(v, {"avisados": avisados})


@router.get("/simular")
def simular(
    diaria: Decimal = Query(gt=0),
    data_inicio: date = Query(),
    dias: int = Query(1, ge=1, le=30),
    hora_inicio: str = Query("08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$"),
    horas_por_dia: int = Query(8, ge=2, le=12),
):
    calc = adicionais.calcular(diaria, data_inicio, dias, hora_inicio, horas_por_dia)
    return {k: v for k, v in calc.items() if k not in ("inicio", "fim")} | {"inicio": calc["inicio"], "fim": calc["fim"]}


@router.get("")
def listar(cidade: str | None = None, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    q = select(Vaga).where(Vaga.status == "aberta", Vaga.data_inicio >= agora().date())
    if cidade:
        q = q.where(Vaga.cidade == cidade)
    vagas = db.scalars(q.order_by(Vaga.urgente.desc(), Vaga.data_inicio)).all()
    minhas = set()
    if u.tipo == "colaborador":
        minhas = set(db.scalars(select(Proposta.vaga_id).where(Proposta.colaborador_id == u.id)).all())
    saida = []
    for v in vagas:
        dist = distancia_km(u.lat, u.lng, v.lat, v.lng)
        if u.tipo == "colaborador" and dist is not None and dist > u.raio_km:
            continue
        saida.append(serial.vaga(v, {"distancia_km": round(dist, 1) if dist is not None else None, "ja_candidatou": v.id in minhas}))
    if u.tipo == "colaborador":
        saida.sort(key=lambda x: (not x["urgente"], x["distancia_km"] if x["distancia_km"] is not None else 999))
        if u.reputacao < 50:
            saida = saida[:10]
    return saida


@router.get("/minhas")
def minhas(u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    vagas = db.scalars(select(Vaga).where(Vaga.empresa_id == u.id).order_by(Vaga.id.desc())).all()
    saida = []
    for v in vagas:
        candidatos = db.scalars(select(Proposta).where(Proposta.vaga_id == v.id, Proposta.status == "aberta")).all()
        saida.append(
            serial.vaga(
                v,
                {
                    "candidatos": len(candidatos),
                    "aguardando_voce": sum(1 for p in candidatos if p.ultima_oferta_por == "colaborador"),
                    "contratados": contratos.ocupadas(db, v.id),
                },
            )
        )
    return saida


@router.get("/{vaga_id}")
def detalhe(vaga_id: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    v = db.get(Vaga, vaga_id)
    if not v:
        raise HTTPException(404, "Vaga não encontrada.")
    if u.tipo == "empresa":
        if v.empresa_id != u.id:
            raise HTTPException(403, "Esta vaga é de outra empresa.")
        props = db.scalars(select(Proposta).where(Proposta.vaga_id == v.id).order_by(Proposta.id.desc())).all()
        cts = db.scalars(select(Contrato).where(Contrato.vaga_id == v.id)).all()
        return serial.vaga(
            v,
            {
                "candidatos": [serial.proposta(p, "empresa") for p in props],
                "contratos": [serial.contrato(c, "empresa") for c in cts],
            },
        )
    sim = contratos.simular(v, u if u.tipo == "colaborador" else None, v.diaria)
    minha = db.scalar(select(Proposta).where(Proposta.vaga_id == v.id, Proposta.colaborador_id == u.id).order_by(Proposta.id.desc()))
    dist = distancia_km(u.lat, u.lng, v.lat, v.lng)
    return serial.vaga(
        v,
        {
            "distancia_km": round(dist, 1) if dist is not None else None,
            "simulacao": {
                "total_diarias": sim["total_diarias"],
                "adicionais": sim["adicionais"],
                "transporte": sim["transporte"],
                "comissao": sim["comissao"],
                "desconto_kit": sim["desconto_kit"],
                "liquido_colaborador": sim["liquido_colaborador"],
                "resumo": sim["resumo"],
            },
            "minha_proposta": serial.proposta(minha, "colaborador") if minha else None,
        },
    )


@router.post("/{vaga_id}/cancelar")
def cancelar(vaga_id: int, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    v = db.get(Vaga, vaga_id)
    if not v or v.empresa_id != u.id:
        raise HTTPException(404, "Vaga não encontrada.")
    if v.status == "cancelada":
        raise HTTPException(400, "A vaga já está cancelada.")
    em_curso = db.scalars(select(Contrato).where(Contrato.vaga_id == v.id, Contrato.status.in_(("em_andamento", "concluido")))).all()
    if em_curso:
        raise HTTPException(400, "Há colaboradores trabalhando nesta vaga. Use 'Relatar problema' no contrato.")
    v.status = "cancelada"
    for p in db.scalars(select(Proposta).where(Proposta.vaga_id == v.id, Proposta.status == "aberta")):
        p.status = "recusada"
    for c in db.scalars(select(Contrato).where(Contrato.vaga_id == v.id, Contrato.status.in_(("aguardando_pix", "confirmado")))):
        contratos.cancelar(db, c, "A empresa cancelou a vaga.")
    v.status = "cancelada"
    db.commit()
    return serial.vaga(v)
