from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import EntregaEpi, Ocorrencia, Treinamento, TreinamentoConcluido, Usuario
from ..schemas import KitPedido, OcorrenciaNova, QuizResposta
from ..security import colaborador
from ..services import seguranca, seguro
from ..utils import agora

router = APIRouter(tags=["seguranca"])
ITENS_KIT = ["2 camisetas BiKô Aí", "Bota de segurança com CA"]


@router.get("/seguranca/status")
def status(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    return seguranca.status(db, u)


@router.post("/seguranca/termo")
def termo(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    u.termo_aceito_em = u.termo_aceito_em or agora()
    db.commit()
    return seguranca.status(db, u)


@router.get("/seguranca/treinamentos")
def treinamentos(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    feitos = set(db.scalars(select(TreinamentoConcluido.treinamento_id).where(TreinamentoConcluido.usuario_id == u.id)))
    return [
        {
            "id": t.id,
            "titulo": t.titulo,
            "cartoes": t.cartoes,
            "pergunta": t.pergunta,
            "opcoes": t.opcoes,
            "duracao_min": t.duracao_min,
            "obrigatorio": t.obrigatorio,
            "concluido": t.id in feitos,
        }
        for t in db.scalars(select(Treinamento).order_by(Treinamento.ordem))
    ]


@router.post("/seguranca/treinamentos/{tid}/concluir")
def concluir(tid: str, dados: QuizResposta, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    t = db.get(Treinamento, tid)
    if not t:
        raise HTTPException(404, "Treinamento não encontrado.")
    if dados.resposta != t.resposta:
        return {"acertou": False, "mensagem": "Não foi dessa vez. Reveja os cartões e tente de novo."}
    if not db.scalar(select(TreinamentoConcluido.id).where(TreinamentoConcluido.usuario_id == u.id, TreinamentoConcluido.treinamento_id == tid)):
        db.add(TreinamentoConcluido(usuario_id=u.id, treinamento_id=tid, nota=100))
    db.commit()
    return {"acertou": True, "mensagem": "Mandou bem!", "status": seguranca.status(db, u)}


@router.post("/seguranca/kit")
def pedir_kit(dados: KitPedido, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    atual = db.scalars(select(EntregaEpi).where(EntregaEpi.usuario_id == u.id).order_by(EntregaEpi.id.desc())).first()
    if atual and atual.status != "pedido":
        raise HTTPException(400, "Seu kit já foi enviado.")
    if atual:
        atual.tamanho_camiseta, atual.numero_bota, atual.endereco_entrega = dados.tamanho_camiseta, dados.numero_bota, dados.endereco_entrega
    else:
        db.add(EntregaEpi(usuario_id=u.id, itens=ITENS_KIT, **dados.model_dump()))
    u.tamanho_camiseta, u.numero_bota = dados.tamanho_camiseta, dados.numero_bota
    db.commit()
    return seguranca.status(db, u)


@router.get("/seguranca/kit")
def ver_kit(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    k = db.scalars(select(EntregaEpi).where(EntregaEpi.usuario_id == u.id).order_by(EntregaEpi.id.desc())).first()
    if not k:
        return None
    return {
        "id": k.id,
        "itens": k.itens,
        "status": k.status,
        "rastreio": k.rastreio,
        "tamanho_camiseta": k.tamanho_camiseta,
        "numero_bota": k.numero_bota,
        "pedido_em": k.pedido_em,
        "recebido_em": k.recebido_em,
        "desconto_pendente": u.kit_saldo,
    }


@router.post("/seguranca/kit/{kid}/confirmar-recebimento")
def recebi_kit(kid: int, request: Request, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    """Ficha eletrônica de entrega de EPI (NR-6): data, hora, IP e navegador."""
    k = db.get(EntregaEpi, kid)
    if not k or k.usuario_id != u.id:
        raise HTTPException(404, "Kit não encontrado.")
    if k.status == "entregue":
        return seguranca.status(db, u)
    k.status = "entregue"
    k.recebido_em = agora()
    k.recebido_ip = request.client.host if request.client else None
    k.recebido_navegador = request.headers.get("user-agent", "")[:300]
    db.commit()
    return seguranca.status(db, u)


@router.post("/ocorrencias")
def nova_ocorrencia(dados: OcorrenciaNova, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    oc = Ocorrencia(usuario_id=u.id, **dados.model_dump())
    db.add(oc)
    db.flush()
    oc.usuario = u
    seguro.tratar_ocorrencia(db, oc)
    db.commit()
    return {"id": oc.id, "status": oc.status, "seguro_acionado": oc.seguro_acionado}


@router.get("/ocorrencias/minhas")
def minhas(u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    return [
        {"id": o.id, "tipo": o.tipo, "descricao": o.descricao, "status": o.status, "seguro_acionado": o.seguro_acionado, "criado_em": o.criado_em}
        for o in db.scalars(select(Ocorrencia).where(Ocorrencia.usuario_id == u.id).order_by(Ocorrencia.id.desc()))
    ]
