"""Operação interna: cadastros, kits, ocorrências, pagamentos manuais e disputas."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import serial
from ..db import get_db
from ..models import (
    CboHistorico, Contrato, Documento, EntregaEpi, FreelancerOcupacao, LogRotina, Ocorrencia, Ocupacao, PerguntaAssistente,
    Usuario, Vaga,
)
from ..schemas import KitEnviar, Reprovar, RespostaEquipe
from ..security import admin
from ..services import ai, contratos, storage
from ..services.notifications import notificar
from ..utils import agora
from .cadastro import enviar_link_senha

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/painel")
def painel(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    contar = lambda q: db.scalar(q) or 0  # noqa: E731
    return {
        "cadastros_em_analise": contar(select(func.count(Usuario.id)).where(Usuario.status == "em_analise")),
        "kits_para_enviar": contar(select(func.count(EntregaEpi.id)).where(EntregaEpi.status == "pedido")),
        "ocorrencias_abertas": contar(select(func.count(Ocorrencia.id)).where(Ocorrencia.status != "resolvida")),
        "disputas": contar(select(func.count(Contrato.id)).where(Contrato.status == "disputa")),
        "aguardando_pix": contar(select(func.count(Contrato.id)).where(Contrato.status == "aguardando_pix")),
        "vagas_abertas": contar(select(func.count(Vaga.id)).where(Vaga.status == "aberta")),
        "profissoes_para_aprovar": contar(select(func.count(Ocupacao.codigo)).where(Ocupacao.aprovacao == "pendente")),
        "profissoes_ativas": contar(select(func.count(Ocupacao.codigo)).where(Ocupacao.ativo.is_(True))),
        "perguntas_sem_resposta": contar(select(func.count(PerguntaAssistente.id)).where(PerguntaAssistente.resolvida.is_(False))),
        "colaboradores_ativos": contar(select(func.count(Usuario.id)).where(Usuario.tipo == "colaborador", Usuario.status == "ativo")),
    }


@router.get("/cadastros")
def cadastros(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    saida = []
    for u in db.scalars(select(Usuario).where(Usuario.status == "em_analise").order_by(Usuario.id)):
        docs = db.scalars(select(Documento).where(Documento.usuario_id == u.id).order_by(Documento.id.desc())).all()
        ultimos = {}
        for d in docs:
            ultimos.setdefault(d.tipo, storage.url_assinada(d.caminho))
        saida.append(
            {
                "id": u.id,
                "nome": u.nome,
                "cpf": u.cpf,
                "nascimento": u.nascimento,
                "email": u.email,
                "whatsapp": u.whatsapp,
                "cidade": u.cidade,
                "documentos": ultimos,
            }
        )
    return saida


@router.post("/cadastros/{uid}/aprovar")
def aprovar(uid: int, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    u = db.get(Usuario, uid)
    if not u or u.status != "em_analise":
        raise HTTPException(404, "Cadastro não está em análise.")
    link = enviar_link_senha(db, u)
    db.commit()
    return {"ok": True, "link_senha": link}


@router.post("/cadastros/{uid}/reprovar")
def reprovar(uid: int, dados: Reprovar, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    u = db.get(Usuario, uid)
    if not u or u.status != "em_analise":
        raise HTTPException(404, "Cadastro não está em análise.")
    u.status = "reprovado"
    u.motivo_reprovacao = dados.motivo
    notificar(db, u, "Precisamos de fotos novas", dados.motivo, canais=("whatsapp", "email"))
    db.commit()
    return {"ok": True}


@router.get("/kits")
def kits(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return [
        {
            "id": k.id,
            "colaborador": k.usuario.nome,
            "tamanho_camiseta": k.tamanho_camiseta,
            "numero_bota": k.numero_bota,
            "endereco": k.endereco_entrega,
            "status": k.status,
            "rastreio": k.rastreio,
            "pedido_em": k.pedido_em,
        }
        for k in db.scalars(select(EntregaEpi).where(EntregaEpi.status != "entregue").order_by(EntregaEpi.id))
    ]


@router.post("/kit/{kid}/enviar")
def enviar_kit(kid: int, dados: KitEnviar, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    k = db.get(EntregaEpi, kid)
    if not k:
        raise HTTPException(404, "Kit não encontrado.")
    k.status = "enviado"
    k.rastreio = dados.rastreio
    k.enviado_em = agora()
    notificar(db, k.usuario, "Seu kit foi enviado!", f"Rastreio: {dados.rastreio or 'entrega local'}. Quando chegar, toque em 'Recebi meu kit' no app.")
    db.commit()
    return {"ok": True}


@router.get("/ocorrencias")
def ocorrencias(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return [
        {
            "id": o.id,
            "colaborador": o.usuario.nome,
            "whatsapp": o.usuario.whatsapp,
            "tipo": o.tipo,
            "gravidade": o.gravidade,
            "descricao": o.descricao,
            "contrato_id": o.contrato_id,
            "lat": o.lat,
            "lng": o.lng,
            "status": o.status,
            "seguro_acionado": o.seguro_acionado,
            "criado_em": o.criado_em,
        }
        for o in db.scalars(select(Ocorrencia).order_by(Ocorrencia.id.desc()).limit(200))
    ]


@router.post("/ocorrencias/{oid}/resolver")
def resolver(oid: int, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    o = db.get(Ocorrencia, oid)
    if not o:
        raise HTTPException(404, "Ocorrência não encontrada.")
    o.status = "resolvida"
    db.commit()
    return {"ok": True}


@router.get("/cbo")
def cbo_status(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    """Situação do robô D-1 das profissões: totais, últimas execuções e mudanças."""
    return {
        "ativas": db.scalar(select(func.count(Ocupacao.codigo)).where(Ocupacao.ativo.is_(True))) or 0,
        "cbo": db.scalar(select(func.count(Ocupacao.codigo)).where(Ocupacao.origem == "cbo")) or 0,
        "usuarios": db.scalar(select(func.count(Ocupacao.codigo)).where(Ocupacao.origem == "usuario", Ocupacao.aprovacao == "aprovada")) or 0,
        "execucoes": [
            {"rotina": l.rotina, "em": l.executada_em, "resumo": l.resumo}
            for l in db.scalars(select(LogRotina).where(LogRotina.rotina.in_(("sync_cbo", "sync_cbo_erro"))).order_by(LogRotina.id.desc()).limit(10))
        ],
        "historico": [
            {"data": h.data_referencia, "codigo": h.codigo, "acao": h.acao, "antes": h.nome_anterior, "depois": h.nome_novo}
            for h in db.scalars(select(CboHistorico).order_by(CboHistorico.id.desc()).limit(50))
        ],
        "sugeridas": [
            {"codigo": o.codigo, "nome": o.nome, "descricao": o.descricao_sugerida, "nivel": o.nivel, "negociavel": o.negociavel,
             "registro_exigido": o.registro_exigido, "por": db.get(Usuario, o.sugerida_por_id).nome if o.sugerida_por_id else None}
            for o in db.scalars(select(Ocupacao).where(Ocupacao.origem == "usuario", Ocupacao.aprovacao == "pendente"))
        ],
    }


@router.post("/cbo/sincronizar")
def cbo_sincronizar(_: Usuario = Depends(admin)):
    """Roda o robô agora (mesmo processo do D-1)."""
    from scripts import sync_cbo

    try:
        return sync_cbo.executar()
    except RuntimeError as e:
        raise HTTPException(502, str(e))


@router.post("/cbo/importar")
async def cbo_importar(arquivo: UploadFile = File(...), _: Usuario = Depends(admin)):
    """Envia o CSV oficial baixado do site do MTE (que exige captcha) e aplica o mesmo processo de carga."""
    import tempfile
    from pathlib import Path

    from scripts import sync_cbo

    with tempfile.TemporaryDirectory() as pasta:
        caminho = Path(pasta) / "cbo.csv"
        caminho.write_bytes(await arquivo.read())
        try:
            return sync_cbo.executar(caminho)
        except RuntimeError as e:
            raise HTTPException(422, str(e))


@router.post("/profissoes/{codigo}/aprovar")
def aprovar_profissao(codigo: str, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    o = db.get(Ocupacao, codigo)
    if not o or o.aprovacao != "pendente":
        raise HTTPException(404, "Profissão pendente não encontrada.")
    sugestao = ai.classificar_profissao(o.codigo, o.nome)
    if sugestao:
        o.nivel, o.negociavel, o.registro_exigido = sugestao["nivel"], sugestao["negociavel"], sugestao["registro_exigido"]
        o.classificado_por = "ia"
    o.aprovacao, o.ativo, o.atualizado_em = "aprovada", True, agora()
    autor = db.get(Usuario, o.sugerida_por_id) if o.sugerida_por_id else None
    if autor and autor.tipo == "colaborador" and not o.registro_exigido and all(x.ocupacao_codigo != o.codigo for x in autor.ocupacoes):
        autor.ocupacoes.append(FreelancerOcupacao(ocupacao_codigo=o.codigo))
    notificar(db, autor, "Profissão aprovada", f'"{o.nome}" já está no BiKô Aí.' + (" Adicionamos ao seu perfil." if autor and autor.tipo == "colaborador" else ""))
    db.commit()
    return {"ok": True}


@router.post("/profissoes/{codigo}/recusar")
def recusar_profissao(codigo: str, dados: Reprovar, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    o = db.get(Ocupacao, codigo)
    if not o or o.aprovacao != "pendente":
        raise HTTPException(404, "Profissão pendente não encontrada.")
    o.aprovacao = "recusada"
    notificar(db, db.get(Usuario, o.sugerida_por_id) if o.sugerida_por_id else None, "Profissão não aprovada", f'"{o.nome}": {dados.motivo}')
    db.commit()
    return {"ok": True}


@router.get("/perguntas")
def perguntas(_: Usuario = Depends(admin), db: Session = Depends(get_db)):
    """Perguntas que o assistente não soube responder (colaboradores e empresas)."""
    return [
        {"id": p.id, "publico": p.publico, "texto": p.texto, "quem": p.usuario.nome if p.usuario else None,
         "resposta_sugerida": p.resposta_sugerida, "criada_em": p.criada_em}
        for p in db.scalars(select(PerguntaAssistente).where(PerguntaAssistente.resolvida.is_(False)).order_by(PerguntaAssistente.id.desc()).limit(200))
    ]


@router.post("/perguntas/{pid}/responder")
def responder_pergunta(pid: int, dados: RespostaEquipe, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    """Responde a pessoa (app, WhatsApp e e-mail). Depois, acrescente a resposta em data/conhecimento.md para a IA aprender."""
    p = db.get(PerguntaAssistente, pid)
    if not p:
        raise HTTPException(404, "Pergunta não encontrada.")
    p.resposta_equipe = dados.resposta
    p.resolvida = True
    p.ensinada = dados.ensinar
    notificar(db, p.usuario, "Resposta da equipe BiKô Aí", f'Você perguntou: "{p.texto[:120]}". {dados.resposta}')
    db.commit()
    if dados.ensinar:
        ai.aprender(p.texto, dados.resposta)  # a IA passa a saber responder perguntas parecidas
    return {"ok": True}


@router.get("/contratos")
def lista_contratos(status: str | None = None, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    q = select(Contrato).order_by(Contrato.id.desc()).limit(200)
    if status:
        q = q.where(Contrato.status == status)
    return [serial.contrato(c, "empresa") | {"comprovante": storage.url_assinada(c.comprovante_url)} for c in db.scalars(q)]


@router.post("/contratos/{cid}/confirmar-pagamento")
def confirmar_pagamento(cid: int, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    """Pix na chave e TED: o financeiro confere o extrato e confirma aqui."""
    c = db.get(Contrato, cid)
    if not c or not contratos.confirmar_pagamento(db, c):
        raise HTTPException(400, "Contrato não está aguardando pagamento.")
    db.commit()
    return serial.contrato(c, "empresa")


@router.post("/contratos/{cid}/resolver-disputa")
def resolver_disputa(cid: int, liberar: bool, _: Usuario = Depends(admin), db: Session = Depends(get_db)):
    c = db.get(Contrato, cid)
    if not c or c.status != "disputa":
        raise HTTPException(400, "Contrato não está em disputa.")
    if liberar:
        c.status = "concluido"
        contratos.liberar_repasse(db, c)
    else:
        contratos.cancelar(db, c, "Disputa analisada: valor devolvido à empresa.")
    db.commit()
    return serial.contrato(c, "empresa")
