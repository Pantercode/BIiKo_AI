"""Regras de negócio com os exemplos da documentação."""
from datetime import date, datetime
from decimal import Decimal

import pytest

from app.services import adicionais, brcode, financeiro, negotiation, whatsapp
from app.services.cbo import classificar
from app.services.dias_uteis import eh_dia_util, eh_feriado, pascoa, proximo_dia_util, somar_dias_uteis
from app.utils import brl, validar_cnpj, validar_cpf


def test_feriados_moveis_e_locais():
    assert pascoa(2026) == date(2026, 4, 5)
    assert eh_feriado(date(2026, 2, 16)) and eh_feriado(date(2026, 2, 17))  # Carnaval
    assert eh_feriado(date(2026, 4, 3))  # Sexta-feira Santa
    assert eh_feriado(date(2026, 6, 4))  # Corpus Christi
    assert eh_feriado(date(2026, 11, 20))  # Consciência Negra
    assert eh_feriado(date(2026, 8, 15)) and eh_feriado(date(2026, 12, 8))  # BH
    assert not eh_dia_util(date(2026, 11, 28))  # sábado


def test_dias_uteis():
    assert proximo_dia_util(date(2026, 11, 27)) == date(2026, 11, 30)  # sexta -> segunda
    assert somar_dias_uteis(date(2026, 11, 27), 2) == date(2026, 12, 1)
    assert proximo_dia_util(date(2026, 11, 19)) == date(2026, 11, 23)  # pula o 20/11


def test_prazo_pix_exemplos_da_documentacao():
    fechou = datetime(2026, 11, 27, 10, 0)
    # serviço seg 07/12: prazo seg 30/11 às 23h59
    assert financeiro.prazo_pix(fechou, datetime(2026, 12, 7, 7, 0)) == datetime(2026, 11, 30, 23, 59)
    # serviço sáb 28/11 às 8h: prazo sáb 6h (2h antes)
    assert financeiro.prazo_pix(fechou, datetime(2026, 11, 28, 8, 0)) == datetime(2026, 11, 28, 6, 0)


def test_repasse_exemplos_da_documentacao():
    # Pix sexta 27/11 15h, serviço sábado: recebe até ter 01/12
    assert financeiro.repasse_previsto(datetime(2026, 11, 27, 15, 0), datetime(2026, 11, 28, 16, 0)).date() == date(2026, 12, 1)
    # serviço 07 e 08/12: recebe no fim do serviço (08/12)
    assert financeiro.repasse_previsto(datetime(2026, 11, 30, 9, 0), datetime(2026, 12, 8, 19, 0)) == datetime(2026, 12, 8, 19, 0)


def test_quem_fica_com_quanto():
    v = financeiro.calcular_valores(Decimal("1160"), kit_saldo=Decimal("40"), fee_mode="descontada", comissao_pct=Decimal("12"))
    assert v["comissao"] == Decimal("139.20")
    assert v["bruto_colaborador"] == Decimal("1020.80")
    assert v["liquido_colaborador"] == Decimal("980.80")
    assert v["total_empresa"] == Decimal("1160.00")
    a = financeiro.calcular_valores(Decimal("1160"), fee_mode="acrescida", comissao_pct=Decimal("12"))
    assert a["total_empresa"] == Decimal("1299.20") and a["liquido_colaborador"] == Decimal("1160.00")
    assert financeiro.calcular_valores(Decimal("1160"), sem_taxa=True)["comissao"] == Decimal("0.00")


def test_adicionais_exemplo_cozinheiro_domingo():
    # domingo 29/11/2026 das 18h às 2h, diária R$ 260 -> R$ 351,00
    d = adicionais.valor_dia(Decimal("260"), date(2026, 11, 29), "18:00", 8)
    assert d["valor"] == "351.00"
    assert d["descricao"] == "domingo +25%, noturno +10%"


def test_transporte():
    assert financeiro.transporte_dia(8) == Decimal("12.50")
    assert financeiro.transporte_dia(30) <= Decimal("80")


def test_boleto_so_com_3_dias_uteis():
    assert not financeiro.boleto_permitido(datetime(2026, 11, 27, 10), datetime(2026, 12, 1, 8))
    assert financeiro.boleto_permitido(datetime(2026, 11, 27, 10), datetime(2026, 12, 3, 8))


def test_negociacao_faixa_passo_e_justificativa():
    negotiation.validar_valor(Decimal("500"), Decimal("620"))
    with pytest.raises(negotiation.NegociacaoErro):
        negotiation.validar_valor(Decimal("500"), Decimal("1300"))  # acima de 250%
    with pytest.raises(negotiation.NegociacaoErro):
        negotiation.validar_valor(Decimal("500"), Decimal("340"))  # abaixo de 70%
    with pytest.raises(negotiation.NegociacaoErro):
        negotiation.validar_valor(Decimal("500"), Decimal("515"))  # fora do passo de R$ 10
    with pytest.raises(negotiation.NegociacaoErro):
        negotiation.validar_justificativa(Decimal("500"), Decimal("620"), "quero mais", "colaborador")
    negotiation.validar_justificativa(Decimal("500"), Decimal("620"), "Tenho especialização em UTI e 8 anos de plantão", "colaborador")


@pytest.mark.parametrize(
    "texto",
    ["me liga 31 99999-8888", "manda pra ana@gmail.com", "veja www.meusite.com", "chama no zap", "wa.me/5531999998888"],
)
def test_bloqueia_contato_externo(texto):
    assert negotiation.contem_contato(texto)


def test_nao_bloqueia_texto_normal():
    assert not negotiation.contem_contato("Levo minhas facas e tenho curso de confeitaria")


def test_whatsapp_comandos():
    assert whatsapp.interpretar("ACEITO 12") == {"acao": "aceitar", "id": 12}
    assert whatsapp.interpretar("recuso 12") == {"acao": "recusar", "id": 12}
    assert whatsapp.interpretar("CONTRA 12 320") == {"acao": "contrapropor", "id": 12, "valor": 320}
    assert whatsapp.interpretar("topo por 320")["valor"] == 320


def test_cbo_regras():
    assert classificar("010105", "Oficial general")["ativo"] is False
    enf = classificar("223505", "Enfermeiro")
    assert enf["nivel"] == "especialista" and enf["negociavel"] and enf["registro_exigido"] == "COREN"
    assert classificar("521125", "Repositor de mercadorias")["negociavel"] is False
    assert classificar("513205", "Cozinheiro geral")["negociavel"] is True


def test_brcode_crc():
    codigo = brcode.gerar("pix@bikoai.com.br", Decimal("363.50"), "BiKô Aí", "Belo Horizonte", "BIKO00000002")
    assert codigo.startswith("000201") and "5406363.50" in codigo
    assert brcode.crc16(codigo[:-4]) == codigo[-4:]
    assert "BIKO AI" in codigo  # sem acento


def test_documentos_e_moeda():
    assert validar_cpf("529.982.247-25") and not validar_cpf("111.111.111-11")
    assert validar_cnpj("11.222.333/0001-81") and not validar_cnpj("11.222.333/0001-80")
    assert brl(Decimal("1160")) == "R$ 1.160,00"
