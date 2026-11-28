"""Garante que nenhuma pergunta se perde: o que o assistente não responde vai para a equipe."""
from sqlalchemy.orm import Session

from ..models import PerguntaAssistente, Usuario

MENSAGEM = (
    "Ainda não consigo responder isso com certeza. Registrei sua pergunta e a equipe BiKô Aí te responde em breve "
    "por aqui e pelo WhatsApp. Enquanto isso, posso ajudar com:"
)


def registrar(db: Session, u: Usuario, publico: str, texto: str) -> None:
    db.add(PerguntaAssistente(usuario_id=u.id, publico=publico, texto=texto[:1000]))
    db.commit()
