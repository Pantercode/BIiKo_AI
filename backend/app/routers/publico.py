"""Rotas abertas por link: identidade digital (QR), validação com assinatura e arquivos assinados."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assinatura, FreelancerOcupacao, Usuario
from ..schemas import Validacao
from ..security import colaborador
from ..services import contratos, seguranca, storage
from ..services.notifications import notificar
from ..utils import agora

router = APIRouter(tags=["publico"])


@router.get("/identidade/qr")
def qr(u: Usuario = Depends(colaborador)):
    q = seguranca.gerar_qr(u.id)
    return {
        **q,
        "nome": u.nome,
        "nivel": u.nivel,
        "reputacao": u.reputacao,
        "bicos": u.bicos_concluidos,
        "foto_url": storage.url_assinada(u.foto_url),
        "verificado": u.status == "ativo" and bool(u.foto_url),
    }


@router.get("/identidade/verificar/{token}")
def verificar(token: str, db: Session = Depends(get_db)):
    uid = seguranca.verificar_qr(token)
    u = db.get(Usuario, uid) if uid else None
    if not u or u.tipo != "colaborador" or u.status != "ativo":
        raise HTTPException(404, "QR Code inválido ou vencido. Peça para a pessoa abrir o app de novo.")
    registros = db.scalars(select(FreelancerOcupacao).where(FreelancerOcupacao.usuario_id == u.id)).all()
    return {
        "nome": u.nome,
        "foto_url": storage.url_assinada(u.foto_url, minutos=5),
        "nivel": u.nivel,
        "reputacao": u.reputacao,
        "bicos": u.bicos_concluidos,
        "verificado": bool(u.foto_url),
        "registros": [
            {"profissao": r.ocupacao.nome if r.ocupacao else r.ocupacao_codigo, "registro": r.registro_profissional}
            for r in registros
            if r.registro_profissional
        ],
        "conferido_em": agora(),
    }


def _assinatura(db: Session, token: str) -> Assinatura:
    a = db.scalar(select(Assinatura).where(Assinatura.token == token))
    if not a:
        raise HTTPException(404, "Link inválido.")
    return a


@router.get("/validar/{token}")
def ver_validacao(token: str, db: Session = Depends(get_db)):
    a = _assinatura(db, token)
    c, p, colab = a.contrato, a.presenca, a.contrato.colaborador
    return {
        "momento": a.momento,
        "status": a.status,
        "colaborador": colab.nome,
        "vaga": c.vaga.titulo,
        "empresa": c.empresa.nome_fantasia or c.empresa.nome,
        "checkin_em": p.checkin_em,
        "checkout_em": p.checkout_em,
        "distancia_m": p.checkin_distancia_m,
        "horas": p.horas_validadas,
        "foto_cadastro": storage.url_assinada(colab.foto_url),
        "selfie": storage.url_assinada(p.selfie_url),
        "fachada": storage.url_assinada(p.fachada_url),
        "foto_saida": storage.url_assinada(p.checkout_foto_url),
        "assinada_em": a.assinada_em,
        "responsavel_nome": a.responsavel_nome,
        "hash": a.hash,
    }


@router.post("/validar/{token}")
def validar(token: str, dados: Validacao, request: Request, db: Session = Depends(get_db)):
    a = _assinatura(db, token)
    if a.status != "pendente":
        raise HTTPException(400, "Esta validação já foi feita.")
    if dados.confirmar and not dados.assinatura:
        raise HTTPException(422, "Assine com o dedo para confirmar.")
    agora_ = agora()
    a.responsavel_nome = dados.nome.strip()
    a.imagem = dados.assinatura
    a.ip = request.client.host if request.client else None
    a.navegador = request.headers.get("user-agent", "")[:300]
    a.assinada_em = agora_
    a.status = "confirmada" if dados.confirmar else "recusada"
    a.motivo_recusa = None if dados.confirmar else (dados.motivo or "Responsável indicou que não é a pessoa ou não está no local.")
    if dados.confirmar and a.momento == "saida" and dados.horas:
        a.horas_confirmadas = dados.horas
        a.presenca.horas_validadas = dados.horas
    registro = {
        "assinatura_id": a.id,
        "contrato": a.contrato_id,
        "momento": a.momento,
        "status": a.status,
        "nome": a.responsavel_nome,
        "em": agora_.isoformat(),
        "ip": a.ip,
        "navegador": a.navegador,
        "imagem_sha256": seguranca.hash_registro({"img": a.imagem}),
        "horas": a.horas_confirmadas,
    }
    a.hash = seguranca.hash_registro(registro)
    c = a.contrato
    if not dados.confirmar:
        c.status = "disputa"
        c.motivo_cancelamento = f"{a.momento.capitalize()} recusada pelo responsável: {a.motivo_recusa}"
        for adm in db.scalars(select(Usuario).where(Usuario.tipo == "admin")):
            notificar(db, adm, f"Validação recusada no contrato #{c.id}", a.motivo_recusa, dados={"contrato_id": c.id}, canais=("app", "email"))
        notificar(db, c.colaborador, "Validação recusada", "O responsável não confirmou sua presença. Nossa equipe vai analisar.", dados={"contrato_id": c.id})
    elif a.momento == "saida" and c.status == "concluido" and contratos.pode_repassar(db, c):
        contratos.liberar_repasse(db, c)
    db.commit()
    return {"ok": True, "status": a.status, "codigo_autenticidade": a.hash}


@router.get("/arquivos/{nome}")
def arquivo(nome: str, exp: int, sig: str):
    p = storage.caminho_valido(nome, exp, sig)
    if not p:
        raise HTTPException(403, "Link expirado.")
    return FileResponse(p, headers={"Cache-Control": "private, max-age=300"})
