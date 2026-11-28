"""Acurácia do assistente e integração com o Gemini (simulada, sem chamada real)."""
import httpx
import pytest

from app.config import settings
from app.services import ai, assistente
from scripts.avaliar_ia import carregar, medir


@pytest.mark.parametrize("arquivo", ["intencoes_treino.csv", "intencoes_teste.csv"])
def test_acuracia_minima_das_regras(arquivo):
    r = medir(carregar(arquivo), assistente.detectar_regras)
    assert r["acuracia"] >= 0.95, r["erros"]


def test_sem_chave_a_ia_fica_desligada(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    assert ai.provedor() is None
    assert ai.classificar_intencao("qualquer coisa") is None


def _resposta_gemini(texto_json: str):
    return {"candidates": [{"content": {"parts": [{"text": "pensando...", "thought": True}, {"text": texto_json}]}, "finishReason": "STOP"}]}


def test_gemini_classifica_quando_as_regras_nao_sabem(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "chave-falsa")
    monkeypatch.setattr(settings, "LLM_PROVEDOR", "auto")
    chamadas = []

    def falso_post(url, headers, json, timeout):
        chamadas.append((url, headers, json))
        return httpx.Response(200, json=_resposta_gemini('{"intencao": "bicos", "confianca": 0.92}'), request=httpx.Request("POST", url))

    monkeypatch.setattr(ai.httpx, "post", falso_post)
    assert ai.provedor() == "gemini"
    # frase que nenhuma regra conhece
    assert assistente.detectar_regras("rola alguma coisa pra eu fazer quinta?") == "livre"
    assert assistente.detectar("rola alguma coisa pra eu fazer quinta?") == "bicos"
    url, headers, corpo = chamadas[0]
    assert settings.GEMINI_MODELO in url and headers["x-goog-api-key"] == "chave-falsa"
    assert corpo["generationConfig"]["responseMimeType"] == "application/json"
    assert corpo["generationConfig"]["responseJsonSchema"]["properties"]["intencao"]["enum"] == ai.INTENCOES


def test_confianca_baixa_ou_erro_volta_para_as_regras(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "chave-falsa")
    monkeypatch.setattr(
        ai.httpx, "post",
        lambda url, **kw: httpx.Response(200, json=_resposta_gemini('{"intencao": "kit", "confianca": 0.2}'), request=httpx.Request("POST", url)),
    )
    assert assistente.detectar("rola alguma coisa?") == "livre"

    def quebra(url, **kw):
        raise httpx.ConnectError("sem rede")

    monkeypatch.setattr(ai.httpx, "post", quebra)
    assert assistente.detectar("rola alguma coisa?") == "livre"  # o app continua funcionando


def test_regras_certas_nao_gastam_chamada(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "chave-falsa")

    def nao_chamar(*a, **kw):
        raise AssertionError("não deveria chamar a IA")

    monkeypatch.setattr(ai.httpx, "post", nao_chamar)
    assert assistente.detectar("machuquei a mão") == "ajuda"
    assert assistente.detectar("quando eu recebo?") == "recebimento"
