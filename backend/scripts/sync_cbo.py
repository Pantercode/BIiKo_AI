"""Robô D-1 das profissões (RPA): roda todo dia, traz todas as profissões do Brasil (CBO) e insere as que faltam.

Uso:
  python -m scripts.sync_cbo                 # baixa das fontes automáticas
  python -m scripts.sync_cbo arquivo.csv     # usa um arquivo local (ex.: o CSV oficial baixado do site do MTE)

Fontes, nesta ordem (usa a primeira que responder com uma lista completa):
  1. CBO_URL do .env (se você tiver um link próprio, por exemplo um espelho do arquivo oficial)
  2. Base dos Dados: cópia aberta e pública do diretório oficial da CBO 2002 (sem captcha)
O site do Ministério do Trabalho (mtecbo.gov.br) exige reCAPTCHA para baixar o CSV oficial, então o robô não o
acessa sozinho. Quando houver atualização oficial mais nova, baixe o CSV lá e envie no painel (Operação > Profissões)
ou rode este script com o arquivo.

Processo: TRUNCATE na tabela de carga (cbo_carga) -> carga completa -> merge na tabela ocupacoes
(insere as ausentes, atualiza nomes, desativa as que saíram) -> histórico do dia em cbo_historico.
"""
import gzip
import io
import logging
import sys
import zipfile
from pathlib import Path

import httpx

from app.config import settings
from app.db import SessionLocal, criar_tabelas
from scripts.import_cbo import ler_csv, sincronizar

log = logging.getLogger("bikoai.cbo")
BASE_DOS_DADOS = "https://storage.googleapis.com/basedosdados-public/one-click-download/br_bd_diretorios_brasil/cbo_2002/cbo_2002.csv.gz"
MINIMO_OCUPACOES = 2000  # proteção: arquivo menor que isso é suspeito e não altera nada


def _descompactar(dados: bytes) -> bytes:
    if dados[:2] == b"\x1f\x8b":
        return gzip.decompress(dados)
    if dados[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(dados)) as z:
            nome = next((n for n in z.namelist() if "ocupa" in n.lower() and n.lower().endswith(".csv")), None)
            if not nome:
                raise ValueError("O ZIP não tem o CSV de ocupações.")
            return z.read(nome)
    return dados


def fontes() -> list[tuple[str, str]]:
    lista = []
    if settings.CBO_URL:
        lista.append(("CBO_URL", settings.CBO_URL))
    lista.append(("Base dos Dados (CBO 2002)", BASE_DOS_DADOS))
    return lista


def baixar() -> tuple[str, dict]:
    erros = []
    for nome, url in fontes():
        try:
            r = httpx.get(url, timeout=120, follow_redirects=True)
            r.raise_for_status()
            ocupacoes = ler_csv(_descompactar(r.content))
            if len(ocupacoes) < MINIMO_OCUPACOES:
                raise ValueError(f"só {len(ocupacoes)} ocupações")
            return f"{nome}: {url}", ocupacoes
        except (httpx.HTTPError, ValueError) as e:
            erros.append(f"{nome}: {e}")
            log.warning("Fonte indisponível (%s): %s", nome, e)
    raise RuntimeError("Nenhuma fonte da CBO respondeu. " + " | ".join(erros))


def executar(arquivo: Path | None = None) -> dict:
    criar_tabelas()
    if arquivo:
        fonte, ocupacoes = f"arquivo:{arquivo.name}", ler_csv(arquivo.read_bytes())
        if len(ocupacoes) < MINIMO_OCUPACOES:
            raise RuntimeError(f"Arquivo suspeito: só {len(ocupacoes)} ocupações. Nada foi alterado.")
    else:
        fonte, ocupacoes = baixar()
    with SessionLocal() as db:
        resumo = sincronizar(db, ocupacoes, fonte=fonte)
    if resumo["novas"] == resumo["alteradas"] == resumo["desativadas"] == resumo["reativadas"] == 0:
        log.info("CBO sem novidades (%s ocupações).", resumo["sem_mudanca"])
    else:
        log.info("CBO atualizada: %s", resumo)
    return resumo


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    print(executar(Path(sys.argv[1]) if len(sys.argv) > 1 else None))


if __name__ == "__main__":
    main()
