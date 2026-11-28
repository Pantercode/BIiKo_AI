from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Notificacao, Usuario
from ..schemas import Mensagem
from ..security import colaborador, empresa, usuario_atual
from ..services import assistente, assistente_empresa

router = APIRouter(tags=["assistente"])


@router.post("/assistente")
def conversar(dados: Mensagem, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    """Assistente do colaborador (app do celular)."""
    return assistente.responder(db, u, dados.texto)


@router.post("/assistente/empresa")
def conversar_empresa(dados: Mensagem, u: Usuario = Depends(empresa), db: Session = Depends(get_db)):
    """Consultor da empresa (portal web)."""
    return assistente_empresa.responder(db, u, dados.texto)


@router.get("/notificacoes")
def notificacoes(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    itens = db.scalars(
        select(Notificacao).where(Notificacao.usuario_id == u.id, Notificacao.canal == "app").order_by(Notificacao.id.desc()).limit(50)
    ).all()
    saida = [{"id": n.id, "titulo": n.titulo, "mensagem": n.mensagem, "dados": n.dados, "lida": n.lida, "criada_em": n.criada_em} for n in itens]
    for n in itens:
        n.lida = True
    db.commit()
    return saida
