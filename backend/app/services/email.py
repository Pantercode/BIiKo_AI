"""E-mail via Resend (ou console em desenvolvimento)."""
import html
import logging

import httpx

from ..config import settings

log = logging.getLogger("bikoai.email")


def html_simples(titulo: str, mensagem: str, link: str | None = None) -> str:
    botao = (
        f'<p><a href="{html.escape(link)}" style="background:#2F6BFF;color:#fff;padding:12px 20px;'
        f'border-radius:10px;text-decoration:none;display:inline-block">Abrir</a></p>'
        if link
        else ""
    )
    return (
        '<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#06102E">'
        f'<h2 style="color:#2F6BFF">{html.escape(titulo)}</h2><p>{html.escape(mensagem)}</p>{botao}'
        '<p style="color:#7a8199;font-size:12px">BiKô Aí · Tem bico? BiKô Aí.</p></div>'
    )


def _enviar_ses(para: str, assunto: str, corpo_html: str) -> str:
    """Amazon SES (pago por envio, muito barato). Credenciais pelas variáveis padrão da AWS ou papel do servidor."""
    import boto3

    try:
        boto3.client("ses", region_name=settings.SES_REGION).send_email(
            Source=settings.EMAIL_FROM,
            Destination={"ToAddresses": [para]},
            Message={"Subject": {"Data": assunto, "Charset": "UTF-8"}, "Body": {"Html": {"Data": corpo_html, "Charset": "UTF-8"}}},
        )
        return "enviada"
    except Exception as e:
        log.warning("Falha no SES: %s", e)
        return "falhou"


def enviar(para: str, assunto: str, corpo_html: str) -> str:
    if settings.EMAIL_PROVEDOR == "ses":
        return _enviar_ses(para, assunto, corpo_html)
    if settings.EMAIL_PROVEDOR != "resend" or not settings.RESEND_API_KEY:
        log.info("[e-mail simulado] para %s: %s", para, assunto)
        return "simulada"
    try:
        r = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={"from": settings.EMAIL_FROM, "to": [para], "subject": assunto, "html": corpo_html},
            timeout=10,
        )
        r.raise_for_status()
        return "enviada"
    except httpx.HTTPError as e:
        log.warning("Falha no e-mail: %s", e)
        return "falhou"
