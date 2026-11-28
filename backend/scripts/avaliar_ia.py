"""Mede a acurácia do assistente em entender o que o colaborador quer.

Uso:
  python -m scripts.avaliar_ia                 # conjunto de teste, regras e (se houver chave) regras + IA
  python -m scripts.avaliar_ia --treino        # conjunto de treino (usado para ajustar as regras)
  python -m scripts.avaliar_ia --erros         # mostra cada frase errada

Com GEMINI_API_KEY (ou LLM_API_KEY) no .env, mede também o modo híbrido (regras + IA) e a IA sozinha.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

from app.services import ai, assistente

PASTA = Path(__file__).resolve().parent.parent / "data" / "avaliacao"


def carregar(nome: str) -> list[tuple[str, str]]:
    with open(PASTA / nome, encoding="utf-8") as f:
        return [(l["texto"], l["intencao"]) for l in csv.DictReader(f, delimiter=";")]


def medir(casos: list[tuple[str, str]], prever) -> dict:
    acertos, erros = 0, []
    confusao: Counter = Counter()
    for texto, certo in casos:
        previsto = prever(texto)
        if previsto == certo:
            acertos += 1
        else:
            erros.append((texto, certo, previsto))
            confusao[(certo, previsto)] += 1
    return {"acuracia": acertos / len(casos), "acertos": acertos, "total": len(casos), "erros": erros, "confusao": confusao}


def ia_sozinha(texto: str) -> str:
    r = ai.classificar_intencao(texto)
    return r["intencao"] if r else "sem_resposta"


def imprimir(nome: str, r: dict, mostrar_erros: bool) -> None:
    print(f"{nome:<22} {r['acuracia'] * 100:6.1f}%  ({r['acertos']}/{r['total']})")
    if mostrar_erros:
        for texto, certo, prev in r["erros"]:
            print(f"    x {texto!r}: esperado {certo}, veio {prev}")


def main() -> None:
    arquivo = "intencoes_treino.csv" if "--treino" in sys.argv else "intencoes_teste.csv"
    erros = "--erros" in sys.argv
    casos = carregar(arquivo)
    print(f"Conjunto: {arquivo} ({len(casos)} frases)\n")
    imprimir("Só regras", medir(casos, assistente.detectar_regras), erros)
    if ai.ativa():
        print(f"\nIA ativa: {ai.provedor()}")
        imprimir("Só IA", medir(casos, ia_sozinha), erros)
        imprimir("Regras + IA (o app)", medir(casos, assistente.detectar), erros)
    else:
        print("\nIA desligada: defina GEMINI_API_KEY no .env para medir o modo com IA.")


if __name__ == "__main__":
    main()
