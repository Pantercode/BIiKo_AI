"""Assistentes especialistas: colaborador (app) e empresa (portal)."""
from datetime import timedelta

import httpx

from app.config import settings
from app.services import ai
from app.utils import agora
from tests.test_fluxo import _colaborador_pronto, _empresa, _h


def test_empresa_assistente_usa_dados_reais(client):
    he = _h(_empresa(client, "consultor@teste.dev"))
    hc = _colaborador_pronto(client, "ajudante@teste.dev")
    data = (agora() + timedelta(days=6)).date().isoformat()
    vaga = client.post("/vagas", headers=he, json={"ocupacao_codigo": "521125", "data_inicio": data, "diaria": "150"}).json()
    client.post("/propostas", headers=hc, json={"vaga_id": vaga["id"]})  # preço fixo: contrata na hora

    r = client.post("/assistente/empresa", headers=he, json={"texto": "tenho algum pagamento pendente?"}).json()
    assert r["intencao"] == "pagamento" and "1 pagamento(s) pendente(s)" in r["texto"]

    r = client.post("/assistente/empresa", headers=he, json={"texto": "quanto pagar a diária de um cozinheiro?"}).json()
    assert r["intencao"] == "preco" and "Cozinheiro" in r["texto"] and "negociável" in r["texto"]

    r = client.post("/assistente/empresa", headers=he, json={"texto": "quanto gastei esse mês?"}).json()
    assert r["intencao"] == "relatorio"

    r = client.post("/assistente/empresa", headers=he, json={"texto": "como funciona o adicional de domingo?"}).json()
    assert "+25%" in r["texto"]  # resposta de especialista vinda da base, sem IA

    # pedido de conselho não cai em atalho pronto: vai para a resposta livre (Gemini quando houver chave)
    r = client.post("/assistente/empresa", headers=he, json={"texto": "vale a pena contratar dois repositores para o sábado?"}).json()
    assert r["intencao"] == "livre"

    # colaborador não usa o consultor da empresa
    assert client.post("/assistente/empresa", headers=hc, json={"texto": "oi"}).status_code == 403


def test_respostas_de_especialista_sem_ia(client):
    hc = _colaborador_pronto(client, "duvidas@teste.dev")
    for pergunta, trecho in [
        ("como funciona o seguro?", "check-in ao check-out"),
        ("qual a taxa do app?", "12%"),
        ("o que acontece se eu faltar?", "15 dias"),
        ("como faço pra virar diamante?", "20 bicos"),
    ]:
        r = client.post("/assistente", headers=hc, json={"texto": pergunta}).json()
        assert trecho in r["texto"], (pergunta, r["texto"])


def test_nenhuma_pergunta_se_perde(client, admin_headers):
    hc = _colaborador_pronto(client, "curioso@teste.dev")
    r = client.post("/assistente", headers=hc, json={"texto": "qual a capital da Mongólia?"}).json()
    assert r.get("registrada") and "equipe" in r["texto"]
    pend = client.get("/admin/perguntas", headers=admin_headers).json()
    p = next(x for x in pend if x["texto"] == "qual a capital da Mongólia?")
    assert client.post(f"/admin/perguntas/{p['id']}/responder", headers=admin_headers, json={"resposta": "É Ulaanbaatar."}).json()["ok"]
    assert all(x["id"] != p["id"] for x in client.get("/admin/perguntas", headers=admin_headers).json())
    avisos = client.get("/notificacoes", headers=hc).json()
    assert any("Ulaanbaatar" in a["mensagem"] for a in avisos)


def test_com_gemini_qualquer_pergunta_tem_resposta_especialista(client, monkeypatch):
    hc = _colaborador_pronto(client, "gemini@teste.dev")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "chave-falsa")
    enviados = []

    def falso_post(url, headers, json, timeout):
        enviados.append(json)
        cfg = json["generationConfig"]
        texto = '{"intencao": "livre", "confianca": 0.9}' if cfg.get("responseMimeType") else "Ulaanbaatar é a capital da Mongólia."
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": texto}]}}]}, request=httpx.Request("POST", url))

    monkeypatch.setattr(ai.httpx, "post", falso_post)
    r = client.post("/assistente", headers=hc, json={"texto": "qual a capital da Mongólia?"}).json()
    assert r["texto"] == "Ulaanbaatar é a capital da Mongólia." and not r.get("registrada")
    sistema = enviados[-1]["systemInstruction"]["parts"][0]["text"]
    assert "<regras_do_negocio>" in sistema and "R$ 980,80" in sistema  # a base inteira vai junto
    assert "dados_da_conta" in enviados[-1]["contents"][0]["parts"][0]["text"]
