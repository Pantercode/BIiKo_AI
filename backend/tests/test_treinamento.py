"""Só pega bico (e só recebe oferta) quem fez os treinamentos de segurança e boas práticas."""
from datetime import timedelta

from app.db import SessionLocal
from app.models import Notificacao, Usuario
from app.utils import agora
from tests.test_fluxo import _colaborador_pronto, _empresa, _h


def test_sem_treinamento_nao_pega_bico_nem_recebe_oferta(client):
    novato = client.post("/auth/registrar", json={"tipo": "colaborador", "nome": "Novato Sem Treino", "email": "novato@teste.dev", "senha": "senha12345", "whatsapp": "31911112222"})
    hn = _h(novato.json()["token"])
    client.patch("/auth/eu", headers=hn, json={"chave_pix": "novato@teste.dev", "turnos": ["manha", "tarde", "noite", "madrugada"]})
    _colaborador_pronto(client, "treinado@teste.dev")
    he = _h(_empresa(client, "padaria@teste.dev"))

    data = (agora() + timedelta(days=7)).date().isoformat()
    vaga = client.post("/vagas", headers=he, json={"ocupacao_codigo": "521125", "data_inicio": data, "diaria": "150"}).json()

    st = client.get("/seguranca/status", headers=hn).json()
    assert st["pode_candidatar"] is False and st["treinamentos"] is False
    r = client.post("/propostas", headers=hn, json={"vaga_id": vaga["id"]})
    assert r.status_code == 403 and "treinamentos" in r.json()["detail"]

    with SessionLocal() as db:
        novato_id = db.query(Usuario).filter_by(email="novato@teste.dev").one().id
        treinado_id = db.query(Usuario).filter_by(email="treinado@teste.dev").one().id
        ofertas = lambda uid: db.query(Notificacao).filter(Notificacao.usuario_id == uid, Notificacao.titulo == "Bico perto de você").count()  # noqa: E731
        assert ofertas(novato_id) == 0  # sem treinamento, não recebe oferta
        assert ofertas(treinado_id) >= 1
