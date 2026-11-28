"""Carga das profissões (CBO) com staging: TRUNCATE da tabela de carga + merge na tabela oficial.

Uso: python -m scripts.import_cbo "CBO2002 - Ocupacao.csv"     (arquivo oficial baixado do site do MTE)
     python -m scripts.import_cbo                               (só a amostra pequena, para desenvolvimento)
A rotina diária automática é scripts/sync_cbo.py.
"""
import csv
import io
import sys
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.db import SessionLocal, criar_tabelas, engine
from app.models import CboCarga, CboGrandeGrupo, CboHistorico, LogRotina, Ocupacao
from app.services import ai, cbo
from app.utils import agora, normalizar, so_digitos

AMOSTRA = Path(__file__).resolve().parent.parent / "data" / "cbo_amostra.csv"
Linha = tuple[str, str | None]  # (nome, família)
LIMITE_IA = 50


def ler_csv(conteudo: bytes) -> dict[str, Linha]:
    """Aceita o CSV oficial do MTE (CODIGO;TITULO, latin-1) e o da Base dos Dados (cbo_2002,descricao,...,descricao_familia)."""
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            texto = conteudo.decode(codificacao)
            break
        except UnicodeDecodeError:
            continue
    primeira = texto.splitlines()[0] if texto else ""
    delim = ";" if primeira.count(";") >= primeira.count(",") else ","
    leitor = csv.reader(io.StringIO(texto), delimiter=delim)
    cabecalho = [normalizar(c) for c in next(leitor, [])]
    i_fam = cabecalho.index("descricao_familia") if "descricao_familia" in cabecalho else None
    linhas: dict[str, Linha] = {}
    if cabecalho and len(so_digitos(cabecalho[0])) == 6:  # arquivo sem cabeçalho
        leitor = csv.reader(io.StringIO(texto), delimiter=delim)
    for linha in leitor:
        if len(linha) < 2:
            continue
        codigo = so_digitos(linha[0])
        if len(codigo) == 6:
            familia = " ".join(linha[i_fam].split()) if i_fam is not None and len(linha) > i_fam else None
            linhas[codigo] = (" ".join(linha[1].split()), familia or None)  # tira espaços duplos da fonte
    return linhas


def _truncate_carga(db: Session) -> None:
    if engine.dialect.name == "postgresql":
        db.execute(text("TRUNCATE TABLE cbo_carga"))
    else:
        db.execute(delete(CboCarga))


def sincronizar(db: Session, ocupacoes: dict[str, Linha], fonte: str = "arquivo", usar_ia: bool = True,
                data_referencia: date | None = None, desativar_ausentes: bool = True) -> dict:
    """1) TRUNCATE + carga na staging; 2) merge na tabela oficial; 3) histórico do dia."""
    ref = data_referencia or (agora().date() - timedelta(days=1))  # D-1
    for cod, nome in cbo.GRANDES_GRUPOS.items():
        db.merge(CboGrandeGrupo(codigo=cod, nome=nome))

    # 1) staging
    _truncate_carga(db)
    db.add_all(CboCarga(codigo=c, nome=n, familia=f, fonte=fonte) for c, (n, f) in ocupacoes.items())
    db.flush()

    # 2) merge
    resumo = {"novas": 0, "alteradas": 0, "desativadas": 0, "reativadas": 0, "sem_mudanca": 0, "total_fonte": len(ocupacoes)}
    existentes = {o.codigo: o for o in db.scalars(select(Ocupacao).where(Ocupacao.origem == "cbo"))}
    # IA só para as novidades do dia (poucas); a carga inicial inteira usa as regras da CBO
    usar_ia = usar_ia and sum(1 for c in ocupacoes if c not in existentes) <= LIMITE_IA

    def historico(codigo, acao, antes=None, depois=None):
        db.add(CboHistorico(data_referencia=ref, codigo=codigo, acao=acao, nome_anterior=antes, nome_novo=depois, fonte=fonte[:300]))

    for carga in db.scalars(select(CboCarga)):
        o = existentes.get(carga.codigo)
        if o is None:  # não está presente: insere
            regra = cbo.classificar(carga.codigo, carga.nome)
            por = "regra"
            if usar_ia and regra["ativo"]:
                sugestao = ai.classificar_profissao(carga.codigo, carga.nome)
                if sugestao:
                    regra.update(sugestao)
                    por = "ia"
            db.add(Ocupacao(codigo=carga.codigo, nome=carga.nome, familia=carga.familia, nome_busca=cbo.texto_busca(carga.nome, carga.familia),
                            classificado_por=por, origem="cbo", **regra))
            historico(carga.codigo, "nova", depois=carga.nome)
            resumo["novas"] += 1
        elif o.nome != carga.nome or (carga.familia and o.familia != carga.familia):
            if o.nome != carga.nome:
                historico(carga.codigo, "alterada", o.nome, carga.nome)
                resumo["alteradas"] += 1
            o.nome, o.familia = carga.nome, carga.familia or o.familia
            o.nome_busca, o.atualizado_em = cbo.texto_busca(o.nome, o.familia), agora()
        elif not o.ativo and o.grande_grupo != 0:
            o.ativo, o.atualizado_em = True, agora()
            historico(carga.codigo, "reativada", depois=o.nome)
            resumo["reativadas"] += 1
        else:
            resumo["sem_mudanca"] += 1

    if desativar_ausentes:
        for codigo, o in existentes.items():
            if codigo not in ocupacoes and o.ativo:
                o.ativo, o.atualizado_em = False, agora()  # nunca apaga: só desativa
                historico(codigo, "desativada", antes=o.nome)
                resumo["desativadas"] += 1
    db.add(LogRotina(rotina="sync_cbo", resumo={**resumo, "fonte": fonte, "data_referencia": ref.isoformat()}))
    db.commit()
    return resumo


def importar_amostra(db: Session) -> dict:
    """Amostra pequena para desenvolvimento: só insere, não desativa nada."""
    return sincronizar(db, ler_csv(AMOSTRA.read_bytes()), fonte="amostra", usar_ia=False, desativar_ausentes=False)


def main() -> None:
    criar_tabelas()
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else AMOSTRA
    with SessionLocal() as db:
        if caminho == AMOSTRA:
            print(importar_amostra(db))
        else:
            print(sincronizar(db, ler_csv(caminho.read_bytes()), fonte=f"arquivo:{caminho.name}"))


if __name__ == "__main__":
    main()
