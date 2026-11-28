from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import serial
from ..config import settings
from ..db import get_db
from ..models import Assinatura, Avaliacao, Bonus, Contrato, Presenca, Responsavel, Usuario
from ..schemas import Avaliar, BonusNovo, Checkin, Checkout, CodigoInicio, Comprovante, Disputa, Pagar
from ..security import colaborador, empresa, usuario_atual
from ..services import brcode, contratos, financeiro, kyc, payments, reputacao, seguranca, storage
from ..services.notifications import notificar, notificar_contato
from ..utils import agora, brl, distancia_m, token_url

router = APIRouter(prefix="/contratos", tags=["contratos"])
JANELA_CHECKIN_ANTES = timedelta(hours=2)


def _contrato(db: Session, cid: int, u: Usuario) -> Contrato:
    c = db.get(Contrato, cid)
    if not c or u.id not in (c.colaborador_id, c.empresa_id):
        raise HTTPException(404, "Contrato não encontrado.")
    return c


def _visao(u: Usuario) -> str:
    return "empresa" if u.tipo == "empresa" else "colaborador"


@router.get("")
def listar(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    campo = Contrato.empresa_id if u.tipo == "empresa" else Contrato.colaborador_id
    cs = db.scalars(select(Contrato).where(campo == u.id).order_by(Contrato.id.desc())).all()
    return [serial.contrato(c, _visao(u)) for c in cs]


@router.get("/{cid}")
def detalhe(cid: int, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return serial.contrato(_contrato(db, cid, u), _visao(u))


@router.post("/{cid}/pagar")
def pagar(cid: int, dados: Pagar, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status != "aguardando_pix":
        raise HTTPException(400, "Este contrato não está aguardando pagamento.")
    if dados.forma == "boleto" and not financeiro.boleto_permitido(agora(), c.inicio_servico):
        raise HTTPException(400, "Boleto só para serviços daqui a 3 dias úteis ou mais. Use Pix ou cartão.")
    try:
        cob = payments.criar_cobranca(c, dados.forma)
    except payments.PagamentoErro as e:
        raise HTTPException(502, str(e))
    c.forma_pagamento = dados.forma
    c.cobranca_id = cob["id"]
    c.cobranca_dados = cob
    db.commit()
    return {"contrato": serial.contrato(c, "empresa"), "cobranca": cob}


@router.post("/{cid}/comprovante")
def comprovante(cid: int, dados: Comprovante, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status != "aguardando_pix":
        raise HTTPException(400, "Este contrato não está aguardando pagamento.")
    try:
        c.comprovante_url = storage.salvar_base64(dados.imagem, f"comprovante-{c.id}")
    except storage.ArquivoErro as e:
        raise HTTPException(422, str(e))
    for adm in db.scalars(select(Usuario).where(Usuario.tipo == "admin")):
        notificar(db, adm, "Comprovante de TED", f"Contrato #{c.id}: conferir {brl(c.total_empresa)}.", dados={"contrato_id": c.id}, canais=("app", "email"))
    db.commit()
    return {"ok": True, "mensagem": "Recebemos o comprovante. O financeiro confere e confirma."}


@router.post("/{cid}/iniciar")
def iniciar(cid: int, dados: CodigoInicio, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    """Atendimento em casa: o contratante confere a identidade e passa o código de 4 dígitos."""
    c = _contrato(db, cid, u)
    if not c.codigo_inicio:
        raise HTTPException(400, "Este bico não usa código de início.")
    if dados.codigo.strip() != c.codigo_inicio:
        raise HTTPException(400, "Código incorreto. Peça o código para quem vai te receber.")
    c.iniciado_com_codigo_em = agora()
    db.commit()
    return {"ok": True}


def _dia_atual(c: Contrato) -> dict | None:
    idx = len(c.presencas)
    return c.detalhe_dias[idx] if idx < len(c.detalhe_dias) else None


def _avisar_responsaveis(db: Session, c: Contrato, a: Assinatura, titulo: str, mensagem: str) -> None:
    link = f"{settings.WEB_URL}/validar/{a.token}"
    resp = db.scalars(select(Responsavel).where(Responsavel.empresa_id == c.empresa_id, Responsavel.valida_presenca.is_(True))).all()
    for r in resp:
        notificar_contato(db, r.nome, r.email, r.whatsapp, titulo, mensagem, link)
    notificar(db, c.empresa, titulo, mensagem, dados={"contrato_id": c.id, "link": link})


@router.post("/{cid}/checkin")
def checkin(cid: int, dados: Checkin, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status not in ("confirmado", "em_andamento"):
        raise HTTPException(400, "O check-in só é liberado depois do Pix da empresa.")
    if not seguranca.status(db, u)["kit_recebido"]:
        raise HTTPException(403, "Confirme o recebimento do seu kit antes do check-in.")
    if any(p.checkout_em is None for p in c.presencas):
        raise HTTPException(400, "Você já fez check-in. Faça o check-out ao sair.")
    dia = _dia_atual(c)
    if not dia:
        raise HTTPException(400, "Todos os dias deste bico já foram registrados.")
    inicio, fim = datetime.fromisoformat(dia["inicio"]), datetime.fromisoformat(dia["fim"])
    agora_ = agora()
    if agora_ < inicio - JANELA_CHECKIN_ANTES or agora_ > fim:
        raise HTTPException(400, f"O check-in deste dia abre às {(inicio - JANELA_CHECKIN_ANTES).strftime('%d/%m %H:%M')}.")
    if c.codigo_inicio and not c.iniciado_com_codigo_em:
        raise HTTPException(400, "Digite o código de 4 dígitos que o contratante vai te passar.")

    dist = distancia_m(dados.lat, dados.lng, c.vaga.lat, c.vaga.lng)
    if c.vaga.lat is not None and dist is None:
        raise HTTPException(400, "Ative a localização para fazer o check-in.")
    if dist is not None and dist > settings.CERCA_METROS:
        raise HTTPException(400, f"Você está a {int(dist)} m do local. O check-in é liberado a até {settings.CERCA_METROS} m.")

    selfie_nome = fachada_nome = None
    try:
        if dados.selfie:
            selfie_nome = storage.salvar_base64(dados.selfie, f"selfie-checkin-{c.id}")
        if dados.fachada:
            fachada_nome = storage.salvar_base64(dados.fachada, f"fachada-{c.id}")
    except storage.ArquivoErro as e:
        raise HTTPException(422, str(e))
    if selfie_nome:
        comp = kyc.comparar_rosto(storage.ler(u.foto_url) if u.foto_url else None, storage.ler(selfie_nome))
        if not comp["confere"]:
            raise HTTPException(403, "A selfie não confere com a foto do cadastro. Tente de novo com boa luz.")

    p = Presenca(
        contrato_id=c.id,
        checkin_em=agora_,
        checkin_lat=dados.lat,
        checkin_lng=dados.lng,
        checkin_distancia_m=round(dist, 1) if dist is not None else None,
        selfie_url=selfie_nome,
        fachada_url=fachada_nome,
    )
    db.add(p)
    db.flush()
    c.status = "em_andamento"
    a = Assinatura(contrato_id=c.id, presenca_id=p.id, momento="chegada", token=token_url())
    db.add(a)
    db.flush()
    _avisar_responsaveis(db, c, a, f"{u.nome.split()[0]} chegou", f"{c.vaga.titulo}: confira a foto e assine a chegada.")
    db.commit()
    db.refresh(c)
    return serial.contrato(c, "colaborador")


@router.post("/{cid}/checkout")
def checkout(cid: int, dados: Checkout, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    aberta = next((p for p in c.presencas if p.checkout_em is None), None)
    if c.status != "em_andamento" or not aberta:
        raise HTTPException(400, "Faça o check-in antes do check-out.")
    agora_ = agora()
    aberta.checkout_em = agora_
    aberta.checkout_lat = dados.lat
    aberta.checkout_lng = dados.lng
    if dados.foto:
        try:
            aberta.checkout_foto_url = storage.salvar_base64(dados.foto, f"checkout-{c.id}")
        except storage.ArquivoErro as e:
            raise HTTPException(422, str(e))
    aberta.horas_validadas = round((agora_ - aberta.checkin_em).total_seconds() / 3600, 2)
    if len(c.presencas) >= c.dias:
        c.status = "concluido"
    a = Assinatura(contrato_id=c.id, presenca_id=aberta.id, momento="saida", token=token_url())
    db.add(a)
    db.flush()
    _avisar_responsaveis(
        db, c, a, f"{u.nome.split()[0]} saiu", f"{c.vaga.titulo}: confirme as horas e assine. Sem resposta em 12 horas, a saída é confirmada."
    )
    db.commit()
    return serial.contrato(c, "colaborador")


@router.post("/{cid}/concluir")
def concluir(cid: int, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    """A empresa confirma o serviço: o repasse sai na hora."""
    c = _contrato(db, cid, u)
    if c.status not in ("em_andamento", "concluido") or not c.presencas:
        raise HTTPException(400, "O serviço só pode ser confirmado depois do check-in.")
    agora_ = agora()
    for p in c.presencas:
        if p.checkout_em is None:
            p.checkout_em = agora_
            p.horas_validadas = round((agora_ - p.checkin_em).total_seconds() / 3600, 2)
    for a in db.scalars(select(Assinatura).where(Assinatura.contrato_id == c.id, Assinatura.status == "pendente")):
        a.status = "confirmada"
        a.responsavel_nome = u.nome
        a.assinada_em = agora_
        a.hash = seguranca.hash_registro({"contrato": c.id, "momento": a.momento, "por": u.id, "em": agora_, "via": "concluir"})
    c.status = "concluido"
    contratos.liberar_repasse(db, c)
    db.commit()
    return serial.contrato(c, "empresa")


@router.post("/{cid}/disputa")
def disputa(cid: int, dados: Disputa, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status in ("repassado", "cancelado", "aguardando_pix"):
        raise HTTPException(400, "Não é possível abrir disputa neste momento.")
    c.status = "disputa"
    c.motivo_cancelamento = f"Disputa aberta por {u.tipo}: {dados.motivo}"
    for adm in db.scalars(select(Usuario).where(Usuario.tipo == "admin")):
        notificar(db, adm, f"Disputa no contrato #{c.id}", dados.motivo, dados={"contrato_id": c.id}, canais=("app", "email"))
    outro = c.colaborador if u.tipo == "empresa" else c.empresa
    notificar(db, outro, "Problema relatado", f"Contrato #{c.id}: o pagamento fica retido até a análise da equipe.", dados={"contrato_id": c.id})
    db.commit()
    return serial.contrato(c, _visao(u))


@router.post("/{cid}/avaliar")
def avaliar(cid: int, dados: Avaliar, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status not in ("concluido", "repassado"):
        raise HTTPException(400, "Avalie depois que o serviço terminar.")
    if db.scalar(select(Avaliacao.id).where(Avaliacao.contrato_id == c.id, Avaliacao.autor_id == u.id)):
        raise HTTPException(409, "Você já avaliou este contrato.")
    avaliado = c.colaborador if u.id == c.empresa_id else c.empresa
    db.add(Avaliacao(contrato_id=c.id, autor_id=u.id, avaliado_id=avaliado.id, nota=dados.nota, comentario=dados.comentario))
    db.flush()
    if avaliado.tipo == "colaborador":
        reputacao.atualizar(db, avaliado)
    db.commit()
    return {"ok": True}


@router.post("/{cid}/bonus")
def bonus(cid: int, dados: BonusNovo, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.status in ("cancelado", "falta", "aguardando_pix"):
        raise HTTPException(400, "Bônus só para contratos pagos.")
    b = Bonus(contrato_id=c.id, valor=dados.valor, mensagem=dados.mensagem)
    db.add(b)
    db.flush()
    contratos.recalcular_bonus(db, c)
    if c.status != "repassado":
        c.liquido_colaborador = c.liquido_colaborador + dados.valor
    pix = brcode.gerar(settings.PIX_CHAVE, dados.valor, settings.PIX_NOME, settings.PIX_CIDADE, f"BONUS{b.id:08d}", "Bonus BiKo Ai")
    notificar(
        db,
        c.colaborador,
        "Você ganhou um bônus!",
        f"{serial.nome_empresa(c.empresa)} mandou {brl(dados.valor)}" + (f': "{dados.mensagem}"' if dados.mensagem else "") + ". Vai 100% pra você.",
        dados={"contrato_id": c.id},
    )
    db.commit()
    return {"ok": True, "bonus_total": c.bonus_total, "pix_copia_cola": pix}
