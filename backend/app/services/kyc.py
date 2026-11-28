"""Ponto de integração com o provedor de biometria (prova de vida e comparação facial).

KYC_MODO=manual   -> a equipe confere selfie e documento no painel admin.
KYC_MODO=provedor -> chama KYC_API_URL (unico, idwall, BigID, Serpro Datavalid, Rekognition...).
Adapte `_chamar_provedor` ao contrato do provedor escolhido.
"""
import base64
import logging

import httpx

from ..config import settings

log = logging.getLogger("bikoai.kyc")


def _chamar_provedor(rota: str, corpo: dict) -> dict:
    r = httpx.post(
        f"{settings.KYC_API_URL.rstrip('/')}/{rota}",
        json=corpo,
        headers={"Authorization": f"Bearer {settings.KYC_API_KEY}"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def _b64(dados: bytes | None) -> str | None:
    return base64.b64encode(dados).decode() if dados else None


def analisar_cadastro(cpf: str, selfie: bytes, doc_frente: bytes, doc_verso: bytes | None) -> dict:
    """Retorna {'decisao': 'aprovado'|'reprovado'|'manual', 'motivo': str|None, 'detalhes': dict}."""
    if settings.KYC_MODO != "provedor" or not settings.KYC_API_URL:
        return {"decisao": "manual", "motivo": None, "detalhes": {"modo": "manual"}}
    try:
        res = _chamar_provedor(
            "verificacoes",
            {"cpf": cpf, "selfie": _b64(selfie), "documento_frente": _b64(doc_frente), "documento_verso": _b64(doc_verso)},
        )
    except httpx.HTTPError as e:
        log.warning("Provedor de biometria indisponível: %s", e)
        return {"decisao": "manual", "motivo": None, "detalhes": {"erro": str(e)}}
    aprovado = res.get("prova_de_vida") and res.get("rosto_confere") and res.get("cpf_regular")
    return {
        "decisao": "aprovado" if aprovado else "reprovado",
        "motivo": None if aprovado else res.get("motivo", "Não conseguimos confirmar sua identidade. Tire fotos novas com boa luz."),
        "detalhes": res,
    }


def comparar_rosto(foto_cadastro: bytes | None, selfie: bytes | None) -> dict:
    """Selfie do check-in x foto do cadastro. Em modo manual, aceita e guarda para auditoria."""
    if settings.KYC_MODO != "provedor" or not settings.KYC_API_URL or not foto_cadastro or not selfie:
        return {"confere": True, "modo": "manual"}
    try:
        res = _chamar_provedor("comparacoes", {"foto_a": _b64(foto_cadastro), "foto_b": _b64(selfie)})
        return {"confere": bool(res.get("confere")), "similaridade": res.get("similaridade"), "modo": "provedor"}
    except httpx.HTTPError as e:
        log.warning("Comparação facial indisponível: %s", e)
        return {"confere": True, "modo": "indisponivel"}
