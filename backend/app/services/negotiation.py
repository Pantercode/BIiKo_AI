"""Negociação com + e − (seção 7)."""
import re
from datetime import datetime, timedelta
from decimal import Decimal

from ..models import Lance, Proposta

PASSO = Decimal("10")
FAIXA_MIN = Decimal("0.70")
FAIXA_MAX = Decimal("2.50")
MIN_JUSTIFICATIVA = 15
MAX_RODADAS = 3
PRAZO_HORAS = 24


class NegociacaoErro(Exception):
    pass


_CONTATO = [
    re.compile(r"(?:\d[\s().\-]?){8,}"),  # telefone (8+ dígitos)
    re.compile(r"[\w.+\-]+\s*(@|\(at\)|arroba)\s*[\w\-]+\s*\.\s*\w+", re.I),  # e-mail
    re.compile(r"(https?://|www\.|wa\.me|\b[\w\-]+\.(com|net|org|br|me|io|app|link|ly)\b)", re.I),  # links
    re.compile(r"\b(whats\s?app|zap|telegram|instagram|insta|me chama|meu n[uú]mero)\b", re.I),
]


def contem_contato(texto: str | None) -> bool:
    return bool(texto) and any(p.search(texto) for p in _CONTATO)


def validar_valor(anunciado: Decimal, valor: Decimal) -> None:
    anunciado, valor = Decimal(anunciado), Decimal(valor)
    if valor < anunciado * FAIXA_MIN or valor > anunciado * FAIXA_MAX:
        raise NegociacaoErro(
            f"O valor precisa ficar entre {int(FAIXA_MIN * 100)}% e {int(FAIXA_MAX * 100)}% da diária anunciada."
        )
    if (valor - anunciado) % PASSO != 0:
        raise NegociacaoErro("Use os botões + e −: o valor muda de R$ 10 em R$ 10.")


def validar_justificativa(anunciado: Decimal, valor: Decimal, justificativa: str | None, autor: str) -> None:
    if contem_contato(justificativa):
        raise NegociacaoErro("Por segurança, não envie telefone, e-mail, redes sociais ou links antes do contrato.")
    if autor == "colaborador" and Decimal(valor) > Decimal(anunciado):
        if not justificativa or len(justificativa.strip()) < MIN_JUSTIFICATIVA:
            raise NegociacaoErro(
                f"Explique por que pede mais que o anunciado (mínimo de {MIN_JUSTIFICATIVA} caracteres)."
            )


def expirada(p: Proposta, agora: datetime) -> bool:
    return p.status == "aberta" and agora >= p.expira_em


def _checar_vez(p: Proposta, quem: str, agora: datetime) -> None:
    if p.status != "aberta":
        raise NegociacaoErro("Esta proposta não está mais aberta.")
    if expirada(p, agora):
        p.status = "expirada"
        raise NegociacaoErro("A proposta expirou: ninguém respondeu em 24 horas.")
    if p.ultima_oferta_por == quem:
        raise NegociacaoErro("Agora é a vez da outra parte responder.")


def nova_proposta(vaga, colaborador_id: int, valor: Decimal, justificativa: str | None, agora: datetime) -> Proposta:
    valor = Decimal(valor)
    if vaga.modo_preco != "negociavel" and valor != Decimal(vaga.diaria):
        raise NegociacaoErro("Esta vaga tem preço fixo.")
    validar_valor(vaga.diaria, valor)
    validar_justificativa(vaga.diaria, valor, justificativa, "colaborador")
    p = Proposta(
        vaga_id=vaga.id,
        colaborador_id=colaborador_id,
        valor_atual=valor,
        justificativa=justificativa,
        ultima_oferta_por="colaborador",
        status="aberta",
        expira_em=agora + timedelta(hours=PRAZO_HORAS),
        criada_em=agora,
    )
    p.lances.append(Lance(autor="colaborador", valor=valor, justificativa=justificativa, criado_em=agora))
    return p


def contrapropor(p: Proposta, quem: str, valor: Decimal, justificativa: str | None, agora: datetime) -> Lance:
    _checar_vez(p, quem, agora)
    if p.vaga.modo_preco != "negociavel":
        raise NegociacaoErro("Esta vaga tem preço fixo.")
    rodadas = p.rodadas_colaborador if quem == "colaborador" else p.rodadas_empresa
    if rodadas >= MAX_RODADAS:
        raise NegociacaoErro("Limite de 3 contrapropostas atingido. Aceite ou recuse.")
    valor = Decimal(valor)
    validar_valor(p.vaga.diaria, valor)
    validar_justificativa(p.vaga.diaria, valor, justificativa, quem)
    if quem == "colaborador":
        p.rodadas_colaborador += 1
        if justificativa:
            p.justificativa = justificativa
    else:
        p.rodadas_empresa += 1
    p.valor_atual = valor
    p.ultima_oferta_por = quem
    p.expira_em = agora + timedelta(hours=PRAZO_HORAS)
    lance = Lance(autor=quem, valor=valor, justificativa=justificativa, criado_em=agora)
    p.lances.append(lance)
    return lance


def aceitar(p: Proposta, quem: str, agora: datetime) -> None:
    _checar_vez(p, quem, agora)
    p.status = "aceita"


def recusar(p: Proposta, quem: str, agora: datetime) -> None:
    if p.status != "aberta":
        raise NegociacaoErro("Esta proposta não está mais aberta.")
    p.status = "recusada"
