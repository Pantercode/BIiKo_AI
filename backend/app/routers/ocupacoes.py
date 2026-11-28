from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Ocupacao, Usuario
from ..schemas import ProfissaoSugerida
from ..security import usuario_atual
from ..services import cbo, pricing
from ..services.notifications import notificar
from ..utils import normalizar

router = APIRouter(prefix="/ocupacoes", tags=["ocupacoes"])


def _json(o: Ocupacao) -> dict:
    return {
        "codigo": o.codigo,
        "nome": o.nome,
        "nivel": o.nivel,
        "negociavel": o.negociavel,
        "registro_exigido": o.registro_exigido,
        "grande_grupo": o.grande_grupo,
        "familia": o.familia,
        "origem": o.origem,
        "aprovacao": o.aprovacao,
    }


@router.get("")
def buscar(q: str = Query("", max_length=80), limite: int = Query(20, le=50), db: Session = Depends(get_db)):
    consulta = select(Ocupacao).where(Ocupacao.ativo.is_(True))
    termo = normalizar(q)
    if termo:
        for parte in termo.split():
            consulta = consulta.where(Ocupacao.nome_busca.contains(parte))
    itens = db.scalars(consulta.order_by(Ocupacao.nome).limit(200)).all()
    # nomes que começam com o termo primeiro
    itens.sort(key=lambda o: (not o.nome_busca.startswith(termo), len(o.nome)))
    return [_json(o) for o in itens[:limite]]


@router.post("/sugerir")
def sugerir(dados: ProfissaoSugerida, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Colaborador ou empresa cadastra uma profissão que não achou. Fica pendente até a equipe aprovar."""
    nome = " ".join(dados.nome.split()).strip()
    termo = normalizar(nome)
    igual = db.scalar(select(Ocupacao).where(Ocupacao.nome_busca.startswith(termo), Ocupacao.ativo.is_(True)))
    if igual and normalizar(igual.nome) == termo:
        return {"status": "ja_existe", "ocupacao": _json(igual)}
    if not dados.confirmar:
        parecidas = buscar(q=nome, limite=5, db=db)
        if parecidas:
            return {"status": "parecidas", "parecidas": parecidas}
    pendente = db.scalar(select(Ocupacao).where(Ocupacao.origem == "usuario", Ocupacao.nome_busca == termo))
    if pendente:
        return {"status": pendente.aprovacao, "ocupacao": _json(pendente)}
    n = db.scalar(select(func.count(Ocupacao.codigo)).where(Ocupacao.origem == "usuario")) or 0
    oc = Ocupacao(
        codigo=f"U{n + 1:05d}", nome=nome, nome_busca=termo, origem="usuario", aprovacao="pendente", ativo=False,
        sugerida_por_id=u.id, descricao_sugerida=dados.descricao, classificado_por="usuario",
        **{k: v for k, v in cbo.classificar_por_nome(nome).items() if k != "ativo"},
    )
    db.add(oc)
    for adm in db.scalars(select(Usuario).where(Usuario.tipo == "admin")):
        notificar(db, adm, "Profissão nova para aprovar", f'{u.nome} cadastrou "{nome}".', canais=("app",))
    db.commit()
    return {"status": "pendente", "ocupacao": _json(oc), "mensagem": "Recebemos! A equipe confere e libera em até 1 dia útil. Você recebe um aviso."}


@router.get("/{codigo}")
def detalhe(codigo: str, db: Session = Depends(get_db)):
    o = db.get(Ocupacao, codigo)
    if not o:
        raise HTTPException(404, "Profissão não encontrada.")
    return _json(o)


@router.get("/{codigo}/preco-sugerido")
def preco(codigo: str, cidade: str | None = None, urgente: bool = False, db: Session = Depends(get_db)):
    o = db.get(Ocupacao, codigo)
    if not o or not o.ativo:
        raise HTTPException(404, "Profissão não encontrada.")
    return pricing.preco_sugerido(db, o, cidade, urgente)
