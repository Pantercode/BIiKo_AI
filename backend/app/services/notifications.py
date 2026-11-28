"""Envia avisos por app, WhatsApp e e-mail e guarda tudo na tabela notificacoes."""
import logging

from sqlalchemy.orm import Session

from ..models import Notificacao, Usuario
from . import email as email_srv
from . import whatsapp

log = logging.getLogger("bikoai.notificacoes")


def notificar(
    db: Session,
    usuario: Usuario | None,
    titulo: str,
    mensagem: str,
    dados: dict | None = None,
    canais: tuple[str, ...] = ("app", "whatsapp", "email"),
    template: str | None = None,
) -> None:
    if usuario is None:
        return
    autorizados = usuario.canais or {}
    for canal in canais:
        status = "enviada"
        destino = None
        if canal == "whatsapp":
            if not autorizados.get("whatsapp", True) or not usuario.whatsapp:
                continue
            destino = usuario.whatsapp
            status = whatsapp.enviar_texto(destino, f"*{titulo}*\n{mensagem}", template=template)
        elif canal == "email":
            if not autorizados.get("email", True) or not usuario.email:
                continue
            destino = usuario.email
            status = email_srv.enviar(destino, titulo, email_srv.html_simples(titulo, mensagem, (dados or {}).get("link")))
        db.add(
            Notificacao(
                usuario_id=usuario.id, destino=destino, canal=canal, titulo=titulo, mensagem=mensagem, dados=dados, status=status
            )
        )


def notificar_contato(db: Session, nome: str, email: str | None, whatsapp_num: str | None, titulo: str, mensagem: str, link: str | None = None) -> None:
    """Avisos para quem não tem conta (responsáveis da empresa)."""
    if whatsapp_num:
        st = whatsapp.enviar_texto(whatsapp_num, f"*{titulo}*\n{mensagem}" + (f"\n{link}" if link else ""))
        db.add(Notificacao(destino=whatsapp_num, canal="whatsapp", titulo=titulo, mensagem=mensagem, dados={"link": link, "nome": nome}, status=st))
    if email:
        st = email_srv.enviar(email, titulo, email_srv.html_simples(titulo, mensagem, link))
        db.add(Notificacao(destino=email, canal="email", titulo=titulo, mensagem=mensagem, dados={"link": link, "nome": nome}, status=st))
