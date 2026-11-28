"""Robô de conhecimento (RPA): faz a IA saber responder cada vez mais perguntas.

Uso:
  python -m scripts.robo_conhecimento                  # rascunha respostas para as perguntas sem resposta
  python -m scripts.robo_conhecimento --cobertura 20   # inventa 20 perguntas por tema e mede quantas o assistente responde

Fluxo: pergunta sem resposta -> robô rascunha com o Gemini (só com base nas regras) -> equipe aprova no painel
(Operação > Perguntas) -> resposta vai para a pessoa e entra na base de conhecimento (no banco).
Precisa de GEMINI_API_KEY no backend/.env.
"""
import sys

from sqlalchemy import select

from app.db import SessionLocal, criar_tabelas
from app.models import LogRotina, PerguntaAssistente
from app.services import ai, assistente, assistente_empresa, faq

TEMAS = {
    "colaborador": [
        "cadastro, selfie, documento e senha", "treinamentos e termo", "kit, uniforme e bota", "achar bicos e vagas",
        "negociar a diária", "check-in, check-out e localização", "quando e quanto recebe, Pix e kit descontado",
        "seguro, acidentes e emergências", "faltas, cancelamentos, reputação e níveis", "transporte e adicionais",
    ],
    "empresa": [
        "publicar vaga e escolher profissão", "preço da diária e adicionais", "negociação com candidatos",
        "formas de pagamento, Pix, boleto e prazos", "validar chegada e saída, assinatura", "cancelar vaga e faltas",
        "relatório, equipe e notas fiscais", "contratar cuidador ou diarista em casa", "riscos trabalhistas",
    ],
}


def rascunhar_pendentes() -> int:
    feitas = 0
    with SessionLocal() as db:
        for p in db.scalars(select(PerguntaAssistente).where(PerguntaAssistente.resolvida.is_(False), PerguntaAssistente.resposta_sugerida.is_(None))):
            rascunho = ai.rascunhar_resposta(p.texto, p.publico)
            if rascunho:
                p.resposta_sugerida = rascunho
                feitas += 1
        db.add(LogRotina(rotina="robo_conhecimento", resumo={"rascunhos": feitas}))
        db.commit()
    return feitas


def _responde_sem_ia(texto: str, publico: str) -> bool:
    """Teria resposta mesmo sem a IA (dados da conta ou base fixa)?"""
    if publico == "colaborador":
        return assistente.detectar_regras(texto) != "livre" or faq.responder(texto, "colaborador") is not None
    return assistente_empresa.detectar(texto) != "livre" or faq.responder(texto, "empresa") is not None


def cobertura(por_tema: int) -> None:
    total = sem_ia = com_ia = 0
    faltando: list[tuple[str, str]] = []
    for publico, temas in TEMAS.items():
        for tema in temas:
            for q in ai.gerar_perguntas(publico, tema, por_tema):
                total += 1
                if _responde_sem_ia(q, publico):
                    sem_ia += 1
                    com_ia += 1
                    continue
                resposta = ai.rascunhar_resposta(q, publico)
                if resposta and not resposta.startswith("SEM BASE"):
                    com_ia += 1
                else:
                    faltando.append((publico, q))
    if not total:
        print("Não consegui gerar perguntas. Confira GEMINI_API_KEY no backend/.env.")
        return
    print(f"Perguntas geradas: {total}")
    print(f"Respondidas sem IA (dados + base fixa): {sem_ia / total:.0%}")
    print(f"Respondidas com a IA especialista:     {com_ia / total:.0%}")
    if faltando:
        print("\nAinda sem base nas regras (decida e acrescente em data/conhecimento.md):")
        for publico, q in faltando:
            print(f"  [{publico}] {q}")


def main() -> None:
    criar_tabelas()
    if not ai.ativa():
        raise SystemExit("Defina GEMINI_API_KEY no backend/.env para o robô funcionar.")
    if "--cobertura" in sys.argv:
        i = sys.argv.index("--cobertura")
        cobertura(int(sys.argv[i + 1]) if len(sys.argv) > i + 1 else 10)
    else:
        print(f"Rascunhos criados: {rascunhar_pendentes()}. Aprove no painel: Operação > Perguntas.")


if __name__ == "__main__":
    main()
