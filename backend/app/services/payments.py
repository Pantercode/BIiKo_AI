"""Cobranças: Pix (QR dinâmico), Pix na chave, cartão, boleto e TED (seção 14).

Provedores:
- fake  -> desenvolvimento; gera BR Code local e o pagamento é confirmado pelo webhook (ou pelo painel admin).
- asaas -> cobrança com vencimento no Asaas (custódia/split do provedor). Configure ASAAS_API_KEY.
"""
import logging
from datetime import datetime
from decimal import Decimal

import httpx

from ..config import settings
from ..models import Contrato
from ..utils import so_digitos
from . import brcode

log = logging.getLogger("bikoai.pagamentos")

FORMAS = ("pix", "pix_chave", "cartao", "boleto", "ted")


class PagamentoErro(Exception):
    pass


def _pix_chave(contrato: Contrato) -> dict:
    txid = f"BIKO{contrato.id:08d}"
    return {
        "id": f"chave-{contrato.id}-{int(datetime.now().timestamp())}",
        "forma": "pix_chave",
        "pix_copia_cola": brcode.gerar(
            settings.PIX_CHAVE, contrato.total_empresa, settings.PIX_NOME, settings.PIX_CIDADE, txid, f"Contrato {contrato.id}"
        ),
        "identificador": txid,
        "instrucoes": "Copie o código no app do seu banco. A confirmação é feita pelo extrato.",
    }


def _ted(contrato: Contrato) -> dict:
    return {
        "id": f"ted-{contrato.id}",
        "forma": "ted",
        "dados_bancarios": settings.TED_DADOS,
        "identificador": f"BIKO{contrato.id:08d}",
        "instrucoes": "Faça a TED e envie o comprovante. O financeiro confere e confirma.",
    }


class ProvedorFake:
    def criar(self, contrato: Contrato, forma: str) -> dict:
        if forma == "pix_chave":
            return _pix_chave(contrato)
        if forma == "ted":
            return _ted(contrato)
        base = {"id": f"fake-{contrato.id}-{forma}-{int(datetime.now().timestamp())}", "forma": forma}
        if forma == "pix":
            base["pix_copia_cola"] = brcode.gerar(
                settings.PIX_CHAVE, contrato.total_empresa, settings.PIX_NOME, settings.PIX_CIDADE, f"BIKO{contrato.id:08d}"
            )
            base["instrucoes"] = "Pague com o QR Code ou o copia e cola. A confirmação é automática."
        elif forma == "cartao":
            base["link"] = f"{settings.WEB_URL}/pagamento-simulado/{contrato.id}"
        elif forma == "boleto":
            base["link"] = f"{settings.WEB_URL}/boleto-simulado/{contrato.id}"
            base["linha_digitavel"] = "34191.79001 01043.510047 91020.150008 1 00000000000000"
        return base


class ProvedorAsaas:
    TIPOS = {"pix": "PIX", "cartao": "CREDIT_CARD", "boleto": "BOLETO"}

    def _h(self) -> dict:
        return {"access_token": settings.ASAAS_API_KEY, "Content-Type": "application/json"}

    def _cliente(self, contrato: Contrato) -> str:
        e = contrato.empresa
        doc = so_digitos(e.cnpj or e.cpf)
        r = httpx.get(f"{settings.ASAAS_URL}/customers", params={"cpfCnpj": doc}, headers=self._h(), timeout=15)
        r.raise_for_status()
        dados = r.json().get("data") or []
        if dados:
            return dados[0]["id"]
        r = httpx.post(
            f"{settings.ASAAS_URL}/customers",
            json={"name": e.razao_social or e.nome, "cpfCnpj": doc, "email": e.financeiro_email or e.email},
            headers=self._h(),
            timeout=15,
        )
        r.raise_for_status()
        return r.json()["id"]

    def criar(self, contrato: Contrato, forma: str) -> dict:
        if forma == "pix_chave":
            return _pix_chave(contrato)
        if forma == "ted":
            return _ted(contrato)
        corpo = {
            "customer": self._cliente(contrato),
            "billingType": self.TIPOS[forma],
            "value": float(contrato.total_empresa),
            "dueDate": contrato.prazo_pix.date().isoformat(),
            "description": f"BiKô Aí · contrato {contrato.id}",
            "externalReference": str(contrato.id),
        }
        r = httpx.post(f"{settings.ASAAS_URL}/payments", json=corpo, headers=self._h(), timeout=20)
        r.raise_for_status()
        pg = r.json()
        saida = {"id": pg["id"], "forma": forma, "link": pg.get("invoiceUrl"), "boleto": pg.get("bankSlipUrl")}
        if forma == "pix":
            q = httpx.get(f"{settings.ASAAS_URL}/payments/{pg['id']}/pixQrCode", headers=self._h(), timeout=15)
            q.raise_for_status()
            saida["pix_copia_cola"] = q.json().get("payload")
            saida["qr_base64"] = q.json().get("encodedImage")
        return saida


def provedor():
    if settings.PAGAMENTOS_PROVEDOR == "asaas" and settings.ASAAS_API_KEY:
        return ProvedorAsaas()
    return ProvedorFake()


def criar_cobranca(contrato: Contrato, forma: str) -> dict:
    if forma not in FORMAS:
        raise PagamentoErro("Forma de pagamento inválida.")
    try:
        return provedor().criar(contrato, forma)
    except httpx.HTTPError as e:
        log.error("Erro no provedor de pagamento: %s", e)
        raise PagamentoErro("O provedor de pagamento não respondeu. Tente de novo em instantes.") from e


def valor_confere(contrato: Contrato, valor_pago: Decimal | None) -> bool:
    return valor_pago is None or Decimal(str(valor_pago)) >= Decimal(contrato.total_empresa)
