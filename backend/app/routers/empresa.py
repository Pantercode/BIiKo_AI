import csv
import io
from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assinatura, Contrato, Responsavel, Usuario, Vaga
from ..schemas import ResponsavelNovo
from ..security import empresa
from ..utils import dinheiro, so_digitos

router = APIRouter(prefix="/empresa", tags=["empresa"])
STATUS_CONTRATADOS = ("aguardando_pix", "confirmado", "em_andamento", "concluido", "repassado", "disputa")


def _resp(r: Responsavel) -> dict:
    return {"id": r.id, "nome": r.nome, "email": r.email, "whatsapp": r.whatsapp, "valida_presenca": r.valida_presenca, "financeiro": r.financeiro}


@router.get("/responsaveis")
def listar(u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    return [_resp(r) for r in db.scalars(select(Responsavel).where(Responsavel.empresa_id == u.id).order_by(Responsavel.nome))]


@router.post("/responsaveis")
def criar(dados: ResponsavelNovo, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    if not dados.email and not dados.whatsapp:
        raise HTTPException(422, "Informe e-mail ou WhatsApp para o responsável receber os links.")
    r = Responsavel(empresa_id=u.id, **dados.model_dump())
    r.whatsapp = so_digitos(r.whatsapp) or None
    db.add(r)
    db.commit()
    return _resp(r)


@router.delete("/responsaveis/{rid}")
def remover(rid: int, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    r = db.get(Responsavel, rid)
    if not r or r.empresa_id != u.id:
        raise HTTPException(404, "Responsável não encontrado.")
    db.delete(r)
    db.commit()
    return {"ok": True}


def _periodo(mes: str | None) -> tuple[datetime, datetime]:
    hoje = date.today()
    ano, m = (int(x) for x in mes.split("-")) if mes else (hoje.year, hoje.month)
    inicio = datetime(ano, m, 1)
    fim = datetime(ano + (m == 12), (m % 12) + 1, 1)
    return inicio, fim


def _dados(db: Session, u: Usuario, mes: str | None) -> dict:
    inicio, fim = _periodo(mes)
    vagas = db.scalars(select(Vaga).where(Vaga.empresa_id == u.id, Vaga.criada_em >= inicio, Vaga.criada_em < fim)).all()
    cts = db.scalars(
        select(Contrato).where(Contrato.empresa_id == u.id, Contrato.inicio_servico >= inicio, Contrato.inicio_servico < fim).order_by(Contrato.inicio_servico)
    ).all()
    validos = [c for c in cts if c.status in STATUS_CONTRATADOS]
    horas = 0.0
    dias_trab = 0
    linhas = []
    for c in cts:
        h = 0.0
        for p in c.presencas:
            ok = db.scalar(
                select(Assinatura.id).where(Assinatura.presenca_id == p.id, Assinatura.momento == "saida", Assinatura.status.in_(("confirmada", "automatica")))
            )
            if ok and p.horas_validadas:
                h += p.horas_validadas
        if c.status in STATUS_CONTRATADOS:
            horas += h
            dias_trab += len([p for p in c.presencas if p.checkout_em])
        linhas.append(
            {
                "contrato": c.id,
                "data": c.inicio_servico.date().isoformat(),
                "vaga": c.vaga.titulo,
                "profissional": c.colaborador.nome,
                "dias": c.dias,
                "horas_validadas": round(h, 2),
                "diarias": c.valor_diarias - c.adicionais,
                "adicionais": c.adicionais,
                "transporte": c.transporte,
                "bonus": c.bonus_total,
                "total": c.total_empresa + c.bonus_total,
                "pagamento": c.forma_pagamento or "-",
                "situacao": c.status,
            }
        )
    soma = lambda campo: dinheiro(sum((Decimal(l[campo]) for l in linhas if l["situacao"] in STATUS_CONTRATADOS), Decimal(0)))  # noqa: E731
    return {
        "mes": inicio.strftime("%Y-%m"),
        "vagas_publicadas": len(vagas),
        "atividades_oferecidas": sum(v.dias * v.pessoas for v in vagas),
        "contratacoes": len(validos),
        "cancelamentos": len([c for c in cts if c.status in ("cancelado", "falta")]),
        "profissionais_diferentes": len({c.colaborador_id for c in validos}),
        "dias_trabalhados": dias_trab,
        "horas_validadas": round(horas, 2),
        "totais": {
            "diarias": soma("diarias"),
            "adicionais": soma("adicionais"),
            "transporte": soma("transporte"),
            "bonus": soma("bonus"),
            "total": soma("total"),
        },
        "contratos": linhas,
    }


@router.get("/relatorio")
def relatorio(mes: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"), u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    return _dados(db, u, mes)


@router.get("/relatorio.csv")
def relatorio_csv(mes: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"), u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    d = _dados(db, u, mes)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Contrato", "Data", "Vaga", "Profissional", "Dias", "Horas validadas", "Diárias", "Adicionais", "Transporte", "Bônus", "Total", "Pagamento", "Situação"])
    for l in d["contratos"]:
        w.writerow(
            [l["contrato"], l["data"], l["vaga"], l["profissional"], l["dias"], str(l["horas_validadas"]).replace(".", ",")]
            + [f"{Decimal(l[k]):.2f}".replace(".", ",") for k in ("diarias", "adicionais", "transporte", "bonus", "total")]
            + [l["pagamento"], l["situacao"]]
        )
    conteudo = "﻿" + buf.getvalue()  # BOM: o Excel abre com acentos
    return StreamingResponse(
        iter([conteudo]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="bikoai-relatorio-{d["mes"]}.csv"'},
    )
