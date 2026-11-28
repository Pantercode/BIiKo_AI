"""Pix copia e cola (BR Code / EMV) gerado pelo próprio sistema."""
from decimal import Decimal

from ..utils import normalizar


def _campo(id_: str, valor: str) -> str:
    return f"{id_}{len(valor):02d}{valor}"


def crc16(payload: str) -> str:
    crc = 0xFFFF
    for byte in payload.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def _limpo(texto: str, tamanho: int) -> str:
    return normalizar(texto).upper()[:tamanho]


def gerar(chave: str, valor: Decimal, nome: str, cidade: str, txid: str, descricao: str | None = None) -> str:
    conta = _campo("00", "br.gov.bcb.pix") + _campo("01", chave)
    if descricao:
        conta += _campo("02", descricao[:40])
    txid_limpo = "".join(c for c in txid if c.isalnum())[:25] or "***"
    payload = (
        _campo("00", "01")
        + _campo("01", "12")
        + _campo("26", conta)
        + _campo("52", "0000")
        + _campo("53", "986")
        + _campo("54", f"{Decimal(valor):.2f}")
        + _campo("58", "BR")
        + _campo("59", _limpo(nome, 25))
        + _campo("60", _limpo(cidade, 15))
        + _campo("62", _campo("05", txid_limpo))
        + "6304"
    )
    return payload + crc16(payload)
