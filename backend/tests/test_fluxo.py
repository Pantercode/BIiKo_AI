"""Fluxo completo pela API: cadastro, checklist, vaga, negociação, Pix, check-in, assinatura, repasse."""
from datetime import datetime, timedelta
from decimal import Decimal

from app.db import SessionLocal
from app.models import Contrato
from app.utils import agora
from scripts import worker
from tests.conftest import PNG


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def _empresa(client, email="hospital@teste.dev"):
    r = client.post(
        "/auth/registrar",
        json={"tipo": "empresa", "nome": "Hospital Teste", "email": email, "senha": "senha12345", "cnpj": "11.222.333/0001-81", "whatsapp": "31988887777"},
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _colaborador_pronto(client, email="enf@teste.dev"):
    r = client.post("/auth/registrar", json={"tipo": "colaborador", "nome": "Joana Enfermeira", "email": email, "senha": "senha12345", "whatsapp": "31977776666"})
    assert r.status_code == 200, r.text
    h = _h(r.json()["token"])
    assert client.post("/seguranca/termo", headers=h).status_code == 200
    for t in client.get("/seguranca/treinamentos", headers=h).json():
        errado = client.post(f"/seguranca/treinamentos/{t['id']}/concluir", headers=h, json={"resposta": 99}).json()
        assert errado["acertou"] is False
        # a resposta certa não é enviada ao app; o teste consulta pelo arquivo
        import json
        from pathlib import Path

        dados = {x["id"]: x for x in json.loads(Path("data/treinamentos.json").read_text(encoding="utf-8"))}
        assert client.post(f"/seguranca/treinamentos/{t['id']}/concluir", headers=h, json={"resposta": dados[t["id"]]["resposta"]}).json()["acertou"]
    st = client.post("/seguranca/kit", headers=h, json={"tamanho_camiseta": "M", "numero_bota": 37, "endereco_entrega": "Rua da Bahia, 500, Centro"}).json()
    assert st["kit_pedido"] and not st["pode_candidatar"]
    client.patch("/auth/eu", headers=h, json={"chave_pix": "joana@teste.dev", "turnos": ["manha", "tarde", "noite", "madrugada"]})
    assert client.get("/seguranca/status", headers=h).json()["pode_candidatar"]
    return h


def _deslocar_para_agora(cid: int):
    """Traz o serviço para agora, para testar check-in sem esperar o dia."""
    with SessionLocal() as db:
        c = db.get(Contrato, cid)
        inicio = agora() - timedelta(minutes=10)
        novos = []
        for i, d in enumerate(c.detalhe_dias):
            ini = inicio + timedelta(days=i) if i == 0 else inicio + timedelta(hours=1)
            novos.append({**d, "inicio": ini.isoformat(), "fim": (ini + timedelta(hours=12)).isoformat()})
        c.detalhe_dias = novos
        c.inicio_servico = inicio
        db.commit()


def test_fluxo_negociado_completo(client, admin_headers):
    he = _empresa(client)
    hc = _colaborador_pronto(client)

    # profissão com registro exigido
    assert client.post("/auth/eu/profissoes", headers=hc, json={"ocupacao_codigo": "223505"}).status_code == 422
    assert client.post("/auth/eu/profissoes", headers=hc, json={"ocupacao_codigo": "223505", "registro_profissional": "COREN-MG 123456"}).status_code == 200

    sug = client.get("/ocupacoes/223505/preco-sugerido").json()
    assert sug["negociavel"] is True

    from app.services.dias_uteis import eh_dia_util

    data = (agora() + timedelta(days=10)).date()
    while not (eh_dia_util(data) and eh_dia_util(data + timedelta(days=1))):  # sem adicional de fim de semana/feriado
        data += timedelta(days=1)
    r = client.post(
        "/vagas",
        headers=_h(he),
        json={"ocupacao_codigo": "223505", "titulo": "Enfermeiro plantonista", "tipo_colaborador": "especialista",
              "data_inicio": data.isoformat(), "dias": 2, "hora_inicio": "07:00", "horas_por_dia": 12, "diaria": "500",
              "lat": -19.92, "lng": -43.94},
    )
    assert r.status_code == 200, r.text
    vaga = r.json()
    assert vaga["modo_preco"] == "negociavel" and vaga["avisados"] >= 1

    # pedir mais sem justificativa: bloqueado
    assert client.post("/propostas", headers=hc, json={"vaga_id": vaga["id"], "valor": "620"}).status_code == 422
    r = client.post("/propostas", headers=hc, json={"vaga_id": vaga["id"], "valor": "620", "justificativa": "Tenho especialização em UTI e 8 anos de plantão"})
    assert r.status_code == 200, r.text
    pid = r.json()["proposta"]["id"]

    # colaboradora não aceita a própria oferta
    assert client.post(f"/propostas/{pid}/aceitar", headers=hc).status_code == 422
    # empresa vê a justificativa e contrapropõe 580
    cand = client.get(f"/vagas/{vaga['id']}", headers=_h(he)).json()["candidatos"][0]
    assert cand["justificativa"].startswith("Tenho especialização") and Decimal(str(cand["diferenca"])) == 120
    assert client.post(f"/propostas/{pid}/contraproposta", headers=_h(he), json={"valor": "580"}).status_code == 200
    r = client.post(f"/propostas/{pid}/aceitar", headers=hc)
    assert r.status_code == 200, r.text
    c = r.json()["contrato"]
    assert Decimal(str(c["valor_diarias"])) == Decimal("1160")
    assert Decimal(str(c["comissao"])) == Decimal("139.20")
    assert Decimal(str(c["desconto_kit"])) == Decimal("40")
    cid = c["id"]

    # check-in bloqueado antes do Pix
    assert client.post(f"/contratos/{cid}/checkin", headers=hc, json={}).status_code == 400

    # empresa gera o Pix e o webhook confirma
    pg = client.post(f"/contratos/{cid}/pagar", headers=_h(he), json={"forma": "pix"}).json()
    assert pg["cobranca"]["pix_copia_cola"].startswith("000201")
    total = pg["contrato"]["total_empresa"]
    assert client.post("/webhooks/pagamento", json={"status": "pago", "cobranca_id": pg["cobranca"]["id"], "valor": total}).status_code == 401
    r = client.post("/webhooks/pagamento", headers={"X-Webhook-Secret": "segredo-teste"}, json={"status": "pago", "cobranca_id": pg["cobranca"]["id"], "valor": total})
    assert r.json()["confirmado"] is True

    # kit ainda não recebido: check-in bloqueado
    _deslocar_para_agora(cid)
    assert client.post(f"/contratos/{cid}/checkin", headers=hc, json={"lat": -19.92, "lng": -43.94}).status_code == 403
    kit = client.get("/seguranca/kit", headers=hc).json()
    assert client.post(f"/seguranca/kit/{kit['id']}/confirmar-recebimento", headers=hc).json()["pode_checkin"]

    # cerca virtual
    r = client.post(f"/contratos/{cid}/checkin", headers=hc, json={"lat": -19.95, "lng": -43.94})
    assert r.status_code == 400 and "m do local" in r.json()["detail"]

    # dois dias de trabalho, com assinatura do responsável
    for _ in range(2):
        r = client.post(f"/contratos/{cid}/checkin", headers=hc, json={"lat": -19.9201, "lng": -43.9401, "selfie": "data:image/png;base64," + __import__("base64").b64encode(PNG).decode()})
        assert r.status_code == 200, r.text
        assert client.post(f"/contratos/{cid}/checkout", headers=hc, json={}).status_code == 200

    with SessionLocal() as db:
        from app.models import Assinatura

        tokens = [(a.token, a.momento) for a in db.query(Assinatura).filter_by(contrato_id=cid).order_by(Assinatura.id)]
    assert len(tokens) == 4
    vis = client.get(f"/validar/{tokens[0][0]}").json()
    assert vis["colaborador"] == "Joana Enfermeira" and vis["selfie"]
    assert client.post(f"/validar/{tokens[0][0]}", json={"nome": "Roberto Lima", "confirmar": True}).status_code == 422  # sem assinatura
    r = client.post(f"/validar/{tokens[0][0]}", json={"nome": "Roberto Lima", "assinatura": "data:image/png;base64,AAAA"})
    assert len(r.json()["codigo_autenticidade"]) == 64

    det = client.get(f"/contratos/{cid}", headers=hc).json()
    assert det["status"] == "concluido"

    # empresa confirma o serviço: repasse sai na hora, com desconto do kit
    r = client.post(f"/contratos/{cid}/concluir", headers=_h(he))
    assert r.status_code == 200 and r.json()["status"] == "repassado"
    det = client.get(f"/contratos/{cid}", headers=hc).json()
    esperado = Decimal("1160") - Decimal("139.20") + Decimal(str(det["transporte"])) - Decimal("40")
    assert Decimal(str(det["liquido_colaborador"])) == esperado
    eu = client.get("/auth/eu", headers=hc).json()
    assert Decimal(str(eu["kit_saldo"])) == 0 and eu["bicos_concluidos"] == 1

    # avaliação e relatório
    assert client.post(f"/contratos/{cid}/avaliar", headers=_h(he), json={"nota": 5}).status_code == 200
    mes = agora().strftime("%Y-%m")  # o serviço foi trazido para hoje
    rel = client.get(f"/empresa/relatorio?mes={mes}", headers=_h(he)).json()
    assert rel["contratacoes"] == 1 and rel["dias_trabalhados"] == 2
    csv = client.get(f"/empresa/relatorio.csv?mes={mes}", headers=_h(he))
    assert csv.status_code == 200 and "Enfermeiro plantonista" in csv.text


def test_preco_fixo_contrata_na_hora_e_worker_cancela_sem_pix(client):
    he = _empresa(client, "mercado@teste.dev")
    hc = _colaborador_pronto(client, "repositor@teste.dev")
    data = (agora() + timedelta(days=5)).date()
    vaga = client.post(
        "/vagas", headers=_h(he),
        json={"ocupacao_codigo": "521125", "data_inicio": data.isoformat(), "diaria": "150", "hora_inicio": "08:00"},
    ).json()
    assert vaga["modo_preco"] == "fixo"
    assert client.post("/propostas", headers=hc, json={"vaga_id": vaga["id"], "valor": "160", "justificativa": "x" * 20}).status_code == 422
    r = client.post("/propostas", headers=hc, json={"vaga_id": vaga["id"]})
    assert r.status_code == 200 and r.json()["contrato"]
    cid = r.json()["contrato"]["id"]
    assert client.get(f"/vagas/{vaga['id']}", headers=_h(he)).json()["status"] == "preenchida"

    with SessionLocal() as db:
        db.get(Contrato, cid).prazo_pix = agora() - timedelta(minutes=1)
        db.commit()
        res = worker.rodar(db)
    assert res["sem_pix"] >= 1
    assert client.get(f"/contratos/{cid}", headers=hc).json()["status"] == "cancelado"
    assert client.get(f"/vagas/{vaga['id']}", headers=_h(he)).json()["status"] == "aberta"


def test_cadastro_com_selfie_aprovacao_e_senha(client, admin_headers):
    r = client.post(
        "/cadastro/colaborador",
        json={"nome": "Maria Silva", "cpf": "390.533.447-05", "nascimento": "1995-05-10", "email": "maria@teste.dev",
              "whatsapp": "31966665555", "cep": "30130-000", "numero": "100", "raio_km": 12},
    )
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    menor = client.post("/cadastro/colaborador", json={"nome": "Menor", "cpf": "529.982.247-25", "nascimento": "2015-01-01", "email": "m@t.dev", "whatsapp": "31", "cep": "1", "numero": "1"})
    assert menor.status_code == 422
    files = {"selfie": ("s.png", PNG, "image/png"), "doc_frente": ("f.png", PNG, "image/png")}
    assert client.post(f"/cadastro/{token}/documentos", files=files).json()["status"] == "em_analise"
    # não entra antes da senha
    assert client.post("/auth/login", json={"email": "maria@teste.dev", "senha": "qualquer123"}).status_code == 401
    pend = client.get("/admin/cadastros", headers=admin_headers).json()
    uid = next(x["id"] for x in pend if x["email"] == "maria@teste.dev")
    link = client.post(f"/admin/cadastros/{uid}/aprovar", headers=admin_headers).json()["link_senha"]
    r = client.post("/cadastro/definir-senha", json={"token": link.rsplit("/", 1)[1], "senha": "minhasenha1"})
    assert r.status_code == 200
    assert client.post("/auth/login", json={"email": "maria@teste.dev", "senha": "minhasenha1"}).status_code == 200


def test_login_aparelho_novo_pede_codigo(client):
    from app.config import settings

    _empresa(client, "doisfatores@teste.dev")
    settings.LOGIN_2FA = True
    try:
        r = client.post("/auth/login", json={"email": "doisfatores@teste.dev", "senha": "senha12345", "device_id": "celular-novo"}).json()
        assert r["requer_codigo"] is True
        assert client.post("/auth/codigo", json={"email": "doisfatores@teste.dev", "device_id": "celular-novo", "codigo": "000000" if r["codigo_dev"] != "000000" else "111111"}).status_code == 400
        ok = client.post("/auth/codigo", json={"email": "doisfatores@teste.dev", "device_id": "celular-novo", "codigo": r["codigo_dev"]})
        assert ok.status_code == 200 and ok.json()["token"]
    finally:
        settings.LOGIN_2FA = False


def test_identidade_qr_assistente_e_ajuda(client):
    hc = _colaborador_pronto(client, "qr@teste.dev")
    q = client.get("/identidade/qr", headers=hc).json()
    assert client.get(f"/identidade/verificar/{q['token']}").json()["nome"] == "Joana Enfermeira"
    assert client.get("/identidade/verificar/1.1.abc").status_code == 404
    r = client.post("/assistente", headers=hc, json={"texto": "machuquei a mão"}).json()
    assert r["intencao"] == "ajuda" and any(b["valor"] == "192" for b in r["botoes"])
    assert client.post("/assistente", headers=hc, json={"texto": "quando eu recebo?"}).json()["intencao"] == "recebimento"
    assert client.post("/assistente", headers=hc, json={"texto": "cadê meu uniforme?"}).json()["intencao"] == "kit"
    oc = client.post("/ocorrencias", headers=hc, json={"tipo": "acidente", "descricao": "Cortei a mão no estoque"}).json()
    assert oc["seguro_acionado"] is True


def test_exclusao_de_conta(client):
    r = client.post("/auth/registrar", json={"tipo": "colaborador", "nome": "Sai Logo", "email": "sai@teste.dev", "senha": "senha12345"})
    h = _h(r.json()["token"])
    assert client.delete("/auth/eu", headers=h).json()["ok"]
    assert client.get("/auth/eu", headers=h).status_code == 401
    assert datetime  # noqa
