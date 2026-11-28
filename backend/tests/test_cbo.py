"""Robô D-1 das profissões: staging (truncate + carga), merge, histórico e profissões cadastradas por pessoas."""
from datetime import date

from sqlalchemy import select

from app.db import SessionLocal
from app.models import CboCarga, CboHistorico, Ocupacao
from scripts.import_cbo import ler_csv, sincronizar
from tests.test_fluxo import _colaborador_pronto, _empresa, _h

BASE_DOS_DADOS = (
    "cbo_2002,descricao,familia,descricao_familia,subgrupo,descricao_subgrupo,subgrupo_principal,descricao_subgrupo_principal,grande_grupo,descricao_grande_grupo\n"
    '999101,Testador de robôs,9991,Testadores,999,x,99,x,9,"Trabalhadores em serviços de reparação"\n'
    "999102,Calibrador de sensores,9991,Testadores,999,x,99,x,9,x\n"
)
OFICIAL_MTE = "CODIGO;TITULO\n999101;Testador de robôs e drones\n999103;Montador de painéis\n".encode("latin-1")


def test_le_os_dois_formatos():
    bd = ler_csv(BASE_DOS_DADOS.encode())
    assert bd["999101"] == ("Testador de robôs", "Testadores")
    mte = ler_csv(OFICIAL_MTE)
    assert mte["999101"] == ("Testador de robôs e drones", None) and len(mte) == 2


def test_truncate_merge_e_historico(client):
    with SessionLocal() as db:
        # profissão cadastrada por usuário: o robô nunca desativa
        db.add(Ocupacao(codigo="U99999", nome="Profissão de usuário", nome_busca="profissao de usuario", grande_grupo=9,
                        nivel="ajudante", origem="usuario", aprovacao="aprovada", ativo=True))
        db.commit()
        dia1 = sincronizar(db, ler_csv(BASE_DOS_DADOS.encode()), fonte="teste", usar_ia=False, data_referencia=date(2026, 11, 26), desativar_ausentes=False)
        assert dia1["novas"] == 2
        assert db.get(Ocupacao, "999101").familia == "Testadores"
        assert "testadores" in db.get(Ocupacao, "999101").nome_busca  # busca acha pela família

        dia2 = sincronizar(db, {**{c: v for c, v in ler_csv(OFICIAL_MTE).items()}, **{o.codigo: (o.nome, o.familia) for o in db.scalars(select(Ocupacao).where(Ocupacao.origem == "cbo", Ocupacao.codigo.notlike("9991%")))}},
                           fonte="teste", usar_ia=False, data_referencia=date(2026, 11, 27))
        assert dia2["novas"] == 1 and dia2["alteradas"] == 1 and dia2["desativadas"] == 1  # 999103 entra, 999101 muda, 999102 sai
        assert db.scalar(select(CboCarga).where(CboCarga.codigo == "999102")) is None  # staging truncada e recarregada
        assert db.get(Ocupacao, "999102").ativo is False  # desativada, nunca apagada
        assert db.get(Ocupacao, "U99999").ativo is True
        acoes = {(h.codigo, h.acao) for h in db.scalars(select(CboHistorico).where(CboHistorico.data_referencia == date(2026, 11, 27)))}
        assert {("999103", "nova"), ("999101", "alterada"), ("999102", "desativada")} <= acoes


def test_pessoas_cadastram_profissao_e_equipe_aprova(client, admin_headers):
    hc = _colaborador_pronto(client, "dronista@teste.dev")
    r = client.post("/ocupacoes/sugerir", headers=hc, json={"nome": "cozinheiro"}).json()
    assert r["status"] in ("parecidas", "ja_existe")  # já existe algo parecido: sugere antes de criar
    r = client.post("/ocupacoes/sugerir", headers=hc, json={"nome": "Operador de drone agrícola", "confirmar": True}).json()
    assert r["status"] == "pendente"
    codigo = r["ocupacao"]["codigo"]
    assert codigo.startswith("U")
    assert all(o["codigo"] != codigo for o in client.get("/ocupacoes?q=drone").json())  # pendente não aparece

    status = client.get("/admin/cbo", headers=admin_headers).json()
    assert any(s["codigo"] == codigo for s in status["sugeridas"])
    assert client.post(f"/admin/profissoes/{codigo}/aprovar", headers=admin_headers).json()["ok"]
    assert any(o["codigo"] == codigo for o in client.get("/ocupacoes?q=drone").json())
    assert any(p["ocupacao_codigo"] == codigo for p in client.get("/auth/eu", headers=hc).json()["profissoes"])

    # empresa também pode cadastrar
    he = _h(_empresa(client, "fazenda@teste.dev"))
    assert client.post("/ocupacoes/sugerir", headers=he, json={"nome": "Podador de videira", "confirmar": True}).json()["status"] == "pendente"
