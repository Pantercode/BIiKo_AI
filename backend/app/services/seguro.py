"""Seguro de acidentes pessoais e ocorrências (seção 9)."""
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Contrato, Ocorrencia
from . import email as email_srv
from .notifications import notificar

TIPOS_GRAVES = {"acidente", "passei_mal"}


def apolice_para(contrato: Contrato) -> str:
    return f"AP-{contrato.criado_em.year}-{contrato.id:06d}"


def tratar_ocorrencia(db: Session, oc: Ocorrencia) -> None:
    grave = oc.tipo in TIPOS_GRAVES or oc.gravidade == "alta"
    if grave:
        oc.seguro_acionado = True
        oc.status = "em_atendimento"
        email_srv.enviar(
            settings.EMAIL_SEGURO,
            f"[URGENTE] Ocorrência #{oc.id}: {oc.tipo}",
            email_srv.html_simples(
                f"Ocorrência #{oc.id} ({oc.tipo}, gravidade {oc.gravidade})",
                f"Colaborador: {oc.usuario.nome} · WhatsApp {oc.usuario.whatsapp} · contrato {oc.contrato_id or '-'} · "
                f"local {oc.lat},{oc.lng}. Relato: {oc.descricao}",
            ),
        )
    notificar(
        db,
        oc.usuario,
        "Recebemos seu pedido de ajuda",
        (
            "A equipe do seguro já foi acionada e vai falar com você. Em emergência, ligue 192."
            if grave
            else "Nossa equipe vai analisar e responder em breve."
        ),
        dados={"ocorrencia_id": oc.id},
    )
