"""WhatsApp Cloud API (Meta). Sem token configurado, só registra no log."""
import logging
import re

import httpx

from ..config import settings
from ..utils import normalizar, so_digitos

log = logging.getLogger("bikoai.whatsapp")
GRAPH = "https://graph.facebook.com/v21.0"


def _numero(n: str) -> str:
    d = so_digitos(n)
    return d if d.startswith("55") else "55" + d


def enviar_texto(numero: str, texto: str, template: str | None = None) -> str:
    if not settings.WHATSAPP_TOKEN or not settings.WHATSAPP_PHONE_ID:
        log.info("[whatsapp simulado] para %s: %s", numero, texto)
        return "simulada"
    if template == "oferta":
        # Mensagens iniciadas pela empresa precisam de template aprovado pela Meta.
        corpo = {
            "messaging_product": "whatsapp",
            "to": _numero(numero),
            "type": "template",
            "template": {
                "name": settings.WHATSAPP_TEMPLATE_OFERTA,
                "language": {"code": "pt_BR"},
                "components": [{"type": "body", "parameters": [{"type": "text", "text": texto[:1000]}]}],
            },
        }
    else:
        corpo = {"messaging_product": "whatsapp", "to": _numero(numero), "type": "text", "text": {"body": texto[:4000]}}
    try:
        r = httpx.post(
            f"{GRAPH}/{settings.WHATSAPP_PHONE_ID}/messages",
            headers={"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"},
            json=corpo,
            timeout=10,
        )
        r.raise_for_status()
        return "enviada"
    except httpx.HTTPError as e:
        log.warning("Falha no WhatsApp: %s", e)
        return "falhou"


_VALOR = r"(?:r\$\s*)?(\d{2,5})(?:[,.]\d{2})?"


def interpretar(texto: str) -> dict:
    """Entende 'ACEITO 12', 'RECUSO 12', 'CONTRA 12 320' e 'topo por 320'."""
    t = normalizar(texto)
    m = re.match(r"^(aceito|aceita|topo|sim)\s+#?(\d+)$", t)
    if m:
        return {"acao": "aceitar", "id": int(m.group(2))}
    m = re.match(r"^(recuso|recusa|nao)\s+#?(\d+)$", t)
    if m:
        return {"acao": "recusar", "id": int(m.group(2))}
    m = re.match(rf"^(contra|contraproposta)\s+#?(\d+)\s+{_VALOR}$", t)
    if m:
        return {"acao": "contrapropor", "id": int(m.group(2)), "valor": int(m.group(3))}
    m = re.search(rf"\b(topo|faco|aceito)\s+(por|a)\s+{_VALOR}", t)
    if m:
        return {"acao": "contrapropor", "id": None, "valor": int(m.group(3))}
    return {"acao": "conversa", "texto": texto}
