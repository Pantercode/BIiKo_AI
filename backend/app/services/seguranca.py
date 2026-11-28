"""Checklist antes do 1º bico, treinamentos, kit (NR-6), assinatura e identidade digital (seções 9, 11 e 12)."""
import hashlib
import hmac
import json
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import EntregaEpi, Treinamento, TreinamentoConcluido, Usuario

DADOS = Path(__file__).resolve().parent.parent.parent / "data"
QR_JANELA_S = 300


def carregar_treinamentos(db: Session) -> int:
    itens = json.loads((DADOS / "treinamentos.json").read_text(encoding="utf-8"))
    for i, t in enumerate(itens):
        obj = db.get(Treinamento, t["id"]) or Treinamento(id=t["id"])
        obj.titulo = t["titulo"]
        obj.cartoes = t["cartoes"]
        obj.pergunta = t["pergunta"]
        obj.opcoes = t["opcoes"]
        obj.resposta = t["resposta"]
        obj.duracao_min = t.get("duracao_min", 2)
        obj.obrigatorio = t.get("obrigatorio", True)
        obj.ordem = i
        db.add(obj)
    db.commit()
    return len(itens)


def status(db: Session, u: Usuario) -> dict:
    obrig = db.scalars(select(Treinamento.id).where(Treinamento.obrigatorio.is_(True))).all()
    feitos = set(db.scalars(select(TreinamentoConcluido.treinamento_id).where(TreinamentoConcluido.usuario_id == u.id)).all())
    kit = db.scalars(select(EntregaEpi).where(EntregaEpi.usuario_id == u.id).order_by(EntregaEpi.id.desc())).first()
    itens = {
        "termo": u.termo_aceito_em is not None,
        "treinamentos": all(t in feitos for t in obrig) and bool(obrig),
        "kit_pedido": kit is not None,
        "chave_pix": bool(u.chave_pix),
        "kit_recebido": bool(kit and kit.status == "entregue"),
    }
    return {
        **itens,
        "treinamentos_feitos": sorted(feitos),
        "treinamentos_obrigatorios": list(obrig),
        "kit_status": kit.status if kit else None,
        "kit_rastreio": kit.rastreio if kit else None,
        "pode_candidatar": itens["termo"] and itens["treinamentos"] and itens["kit_pedido"] and itens["chave_pix"],
        "pode_checkin": all(itens.values()),
    }


def hash_registro(dados: dict) -> str:
    texto = json.dumps(dados, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# Identidade digital: QR que muda a cada 5 minutos
def _assinar_qr(uid: int, janela: int) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"qr:{uid}:{janela}".encode(), hashlib.sha256).hexdigest()[:20]


def gerar_qr(uid: int, agora_s: float | None = None) -> dict:
    t = agora_s or time.time()
    janela = int(t // QR_JANELA_S)
    return {"token": f"{uid}.{janela}.{_assinar_qr(uid, janela)}", "expira_em_s": int(QR_JANELA_S - (t % QR_JANELA_S))}


def verificar_qr(token: str, agora_s: float | None = None) -> int | None:
    try:
        uid_s, janela_s, assinatura = token.split(".")
        uid, janela = int(uid_s), int(janela_s)
    except ValueError:
        return None
    atual = int((agora_s or time.time()) // QR_JANELA_S)
    if janela != atual:
        return None
    return uid if hmac.compare_digest(_assinar_qr(uid, janela), assinatura) else None
