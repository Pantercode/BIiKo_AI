import hmac
import logging
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Contrato, Proposta, Usuario, Vaga
from ..services import assistente, contratos, negotiation, payments, seguranca, whatsapp
from ..services.negotiation import NegociacaoErro
from ..utils import agora, brl, so_digitos
from .propostas import _fechar

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
log = logging.getLogger("bikoai.webhooks")
EVENTOS_PAGO = {"PAYMENT_RECEIVED", "PAYMENT_CONFIRMED", "pago", "paid", "approved"}


@router.post("/pagamento")
async def pagamento(
    request: Request,
    x_webhook_secret: str | None = Header(default=None),
    asaas_access_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    segredo = x_webhook_secret or asaas_access_token or ""
    if not hmac.compare_digest(segredo, settings.WEBHOOK_SECRET):
        raise HTTPException(401, "Assinatura do webhook inválida.")
    corpo = await request.json()
    if "payment" in corpo:  # formato Asaas
        evento = corpo.get("event")
        pg = corpo["payment"]
        cobranca_id, valor, ref = pg.get("id"), pg.get("value"), pg.get("externalReference")
    else:  # formato genérico
        evento = corpo.get("status")
        cobranca_id, valor, ref = corpo.get("cobranca_id"), corpo.get("valor"), corpo.get("contrato_id")
    if evento not in EVENTOS_PAGO:
        return {"ok": True, "ignorado": evento}
    c = db.scalar(select(Contrato).where(Contrato.cobranca_id == cobranca_id)) if cobranca_id else None
    if not c and ref:
        c = db.get(Contrato, int(ref))
    if not c:
        raise HTTPException(404, "Contrato não encontrado.")
    if not payments.valor_confere(c, Decimal(str(valor)) if valor is not None else None):
        log.warning("Valor pago menor que o devido no contrato %s", c.id)
        raise HTTPException(400, "Valor pago menor que o devido.")
    if c.status == "cancelado":
        log.warning("Pagamento recebido de contrato cancelado %s: estornar", c.id)
        return {"ok": True, "estornar": True}
    confirmado = contratos.confirmar_pagamento(db, c)
    db.commit()
    return {"ok": True, "confirmado": confirmado}


@router.get("/whatsapp")
def verificar(
    modo: str = Query(alias="hub.mode", default=""),
    token: str = Query(alias="hub.verify_token", default=""),
    desafio: str = Query(alias="hub.challenge", default=""),
):
    if modo == "subscribe" and token == settings.WHATSAPP_VERIFY_TOKEN:
        return PlainTextResponse(desafio)
    raise HTTPException(403, "Token de verificação inválido.")


def _proposta_para(db: Session, u: Usuario, ident: int | None) -> Proposta | None:
    q = select(Proposta).where(Proposta.colaborador_id == u.id, Proposta.status == "aberta")
    if ident:
        p = db.scalar(q.where(Proposta.id == ident)) or db.scalar(q.where(Proposta.vaga_id == ident))
        return p
    return db.scalars(q.order_by(Proposta.id.desc())).first()


def processar_mensagem(db: Session, numero: str, texto: str) -> str:
    digitos = so_digitos(numero)
    candidatos = {digitos, digitos[2:] if digitos.startswith("55") else digitos}
    u = db.scalar(select(Usuario).where(Usuario.whatsapp.in_(candidatos), Usuario.tipo == "colaborador"))
    if not u:
        return "Oi! Não achei sua conta. Baixe o app BiKô Aí para se cadastrar."
    cmd = whatsapp.interpretar(texto)
    agora_ = agora()
    try:
        if cmd["acao"] == "aceitar":
            p = _proposta_para(db, u, cmd["id"])
            if p:
                negotiation.aceitar(p, "colaborador", agora_)
                c = _fechar(db, p)
                return f"Fechado! Contrato #{c.id}. Te aviso quando a empresa pagar o Pix."
            v = db.get(Vaga, cmd["id"])
            if v and v.status == "aberta":
                if not seguranca.status(db, u)["pode_candidatar"]:
                    return "Antes do 1º bico, termine o checklist no app: termo, treinamentos, kit e chave Pix."
                p = negotiation.nova_proposta(v, u.id, v.diaria, None, agora_)
                db.add(p)
                db.flush()
                p.vaga, p.colaborador = v, u
                if v.modo_preco == "fixo":
                    p.status = "aceita"
                    c = _fechar(db, p)
                    return f"Fechado! Contrato #{c.id}. Te aviso quando a empresa pagar o Pix."
                return f"Candidatura enviada para {v.titulo} por {brl(v.diaria)}/dia."
            return "Não achei essa oferta aberta."
        if cmd["acao"] == "recusar":
            p = _proposta_para(db, u, cmd["id"])
            if p:
                negotiation.recusar(p, "colaborador", agora_)
            return "Tudo bem, recusado."
        if cmd["acao"] == "contrapropor":
            p = _proposta_para(db, u, cmd["id"])
            if not p:
                return "Não achei negociação aberta. Abra o app para ver suas propostas."
            negotiation.contrapropor(p, "colaborador", Decimal(cmd["valor"]), None, agora_)
            return f"Contraproposta de {brl(cmd['valor'])} enviada."
    except (NegociacaoErro, ValueError, HTTPException) as e:
        return getattr(e, "detail", None) or str(e)
    r = assistente.responder(db, u, texto)
    atalhos = "\n".join(f"- {b['rotulo']}" for b in r.get("botoes", []) if b["acao"] == "enviar")
    return r["texto"] + (f"\n\nVocê pode perguntar:\n{atalhos}" if atalhos else "")


@router.post("/whatsapp")
async def receber(request: Request, db: Session = Depends(get_db)):
    corpo = await request.json()
    for entrada in corpo.get("entry", []):
        for mudanca in entrada.get("changes", []):
            for msg in mudanca.get("value", {}).get("messages", []):
                if msg.get("type") != "text":
                    continue
                numero = msg["from"]
                resposta = processar_mensagem(db, numero, msg["text"]["body"])
                db.commit()
                whatsapp.enviar_texto(numero, resposta)
    return {"ok": True}
