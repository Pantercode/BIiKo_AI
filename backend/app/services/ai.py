"""IA opcional (seção 19). Sem chave, tudo funciona com regras; com chave, a compreensão melhora.

Provedores (escolhidos por LLM_PROVEDOR, padrão "auto"):
- gemini: API do Google Gemini via REST (GEMINI_API_KEY, GEMINI_MODELO)
- claude: API do Claude via SDK oficial `anthropic` (LLM_API_KEY, LLM_MODELO)

A chave fica SÓ no servidor. O app do celular nunca vê a chave: ele chama a nossa API.
"""
import json
import logging
from functools import lru_cache
from pathlib import Path

import httpx

from ..config import settings

log = logging.getLogger("bikoai.ia")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"

INTENCOES = ["ajuda", "bicos", "recebimento", "negociacao", "kit", "saudacao", "livre"]

CONHECIMENTO = Path(__file__).resolve().parent.parent.parent / "data" / "conhecimento.md"

PERSONAS = {
    "colaborador": (
        "Você é o assistente especialista do BiKô Aí no app do COLABORADOR (quem faz os bicos). Fale de forma simples, "
        "curta e gentil, como para alguém com pouca familiaridade com tecnologia: no máximo 4 frases, sem jargão. "
        "Se a pessoa relatar emergência, mande ligar 192 primeiro."
    ),
    "empresa": (
        "Você é o consultor especialista do BiKô Aí no portal da EMPRESA (quem contrata). Responda de forma objetiva e "
        "profissional, com números concretos quando houver, e sugira a próxima ação no portal (Publicar, Pagamentos, "
        "Relatório, Equipe). No máximo 6 frases ou uma lista curta."
    ),
}


def _aprendido() -> str:
    """Perguntas respondidas e aprovadas pela equipe (ficam no banco: funciona em qualquer hospedagem)."""
    try:
        from sqlalchemy import select

        from ..db import SessionLocal
        from ..models import PerguntaAssistente

        with SessionLocal() as db:
            itens = db.execute(
                select(PerguntaAssistente.texto, PerguntaAssistente.resposta_equipe)
                .where(PerguntaAssistente.resolvida.is_(True), PerguntaAssistente.ensinada.is_(True))
                .order_by(PerguntaAssistente.id.desc()).limit(300)
            ).all()
    except Exception:  # banco indisponível: segue só com as regras fixas
        return ""
    if not itens:
        return ""
    linhas = "\n".join(f"- P: {p.strip()}\n  R: {r.strip()}" for p, r in itens if r)
    return f"# Perguntas e respostas aprovadas pela equipe\nUse como verdade quando a pergunta for parecida.\n{linhas}"


@lru_cache(maxsize=1)
def base_conhecimento() -> str:
    """Regras do negócio (data/conhecimento.md) + o que a equipe ensinou pelo painel."""
    fixo = CONHECIMENTO.read_text(encoding="utf-8") if CONHECIMENTO.exists() else ""
    return "\n\n".join(x for x in (fixo, _aprendido()) if x)


def aprender(pergunta: str, resposta: str) -> None:
    """A resposta já está gravada no banco (PerguntaAssistente); só renova a base em memória."""
    base_conhecimento.cache_clear()


def rascunhar_resposta(pergunta: str, publico: str) -> str | None:
    """Rascunho para a equipe aprovar: só com base nas regras; se não souber, diz que não sabe."""
    return _chamar(
        sistema_especialista(publico) + "\n\nVocê está escrevendo um RASCUNHO para a equipe revisar. Se as regras não "
        "trazem a resposta, comece com 'SEM BASE:' e diga o que falta decidir.",
        f"Pergunta de um {publico}: {pergunta}",
        max_tokens=1500,
    )


def gerar_perguntas(publico: str, tema: str, quantidade: int) -> list[str]:
    """Inventa perguntas realistas que um colaborador/empresa faria, para testar a cobertura do assistente."""
    d = _json(
        _chamar(
            "Você cria perguntas de teste para um assistente do app BiKô Aí (bicos/diárias em Belo Horizonte). Escreva "
            "como pessoas reais escrevem no celular: curtas, informais, às vezes com erro de digitação ou gíria.",
            f"Gere {quantidade} perguntas diferentes que um {publico} faria sobre: {tema}.",
            {"type": "object", "properties": {"perguntas": {"type": "array", "items": {"type": "string"}}}, "required": ["perguntas"], "additionalProperties": False},
            max_tokens=4000,
        )
    )
    return [p for p in (d or {}).get("perguntas", []) if isinstance(p, str) and p.strip()][:quantidade]


def sistema_especialista(publico: str) -> str:
    return (
        f"{PERSONAS[publico]}\n\nResponda em português do Brasil. Responda TODA pergunta, sem deixar a pessoa sem "
        "resposta:\n"
        "- Sobre o BiKô Aí (regras, dinheiro, prazos, segurança, níveis, uso do app): use as regras abaixo como verdade.\n"
        "- Sobre a conta da pessoa: use só os dados enviados; nunca invente valores, prazos ou status.\n"
        "- Perguntas gerais (trabalho, transporte, dúvidas do dia a dia, uso do celular): responda de forma útil e breve, "
        "com conhecimento geral, deixando claro quando não é uma regra do BiKô Aí.\n"
        "- Saúde, jurídico ou fiscal: oriente de forma geral e indique um profissional; emergência = ligar 192.\n"
        "- Se depender de um dado que você não tem, diga o que sabe e que a equipe BiKô Aí vai completar a resposta.\n"
        "Não peça nem passe telefone, e-mail ou links de contato.\n\n"
        f"<regras_do_negocio>\n{base_conhecimento()}\n</regras_do_negocio>"
    )

CLASSIFICADOR = (
    "Classifique a mensagem de um trabalhador de bicos (diárias) no app BiKô Aí em UMA intenção:\n"
    "- ajuda: emergência, acidente, machucado, mal-estar, assédio, agressão, ameaça, local inseguro AGORA.\n"
    "- bicos: quer encontrar trabalho, vaga, diária, serviço, oportunidade.\n"
    "- recebimento: quando/quanto recebe, Pix, pagamento, repasse, dinheiro de bico já feito.\n"
    "- negociacao: status de proposta, contraproposta, se a empresa aceitou/respondeu um valor.\n"
    "- kit: uniforme, camiseta, bota, kit (pedido, entrega, tamanho, custo do kit).\n"
    "- saudacao: só cumprimento, sem pedido.\n"
    "- livre: dúvidas gerais sobre regras, seguro (como funciona), taxa, níveis, faltas, cancelamento e qualquer outra coisa.\n"
    "Dúvida sobre como algo funciona é 'livre'; relato de algo acontecendo com a pessoa é a intenção específica. "
    "Responda só o JSON pedido."
)

ESQUEMA_INTENCAO = {
    "type": "object",
    "properties": {
        "intencao": {"type": "string", "enum": INTENCOES},
        "confianca": {"type": "number", "description": "0 a 1"},
    },
    "required": ["intencao", "confianca"],
    "additionalProperties": False,
}

ESQUEMA_PROFISSAO = {
    "type": "object",
    "properties": {
        "nivel": {"type": "string", "enum": ["ajudante", "profissional", "especialista"]},
        "negociavel": {"type": "boolean"},
        "registro_exigido": {"type": ["string", "null"], "description": "Sigla do conselho, ex. COREN, ou null"},
    },
    "required": ["nivel", "negociavel", "registro_exigido"],
    "additionalProperties": False,
}


def provedor() -> str | None:
    escolha = settings.LLM_PROVEDOR.lower()
    if escolha == "nenhum":
        return None
    if escolha in ("auto", "gemini") and settings.GEMINI_API_KEY:
        return "gemini"
    if escolha in ("auto", "claude") and settings.LLM_API_KEY:
        return "claude"
    return None


def ativa() -> bool:
    return provedor() is not None


def _gemini(sistema: str, mensagem: str, esquema: dict | None, max_tokens: int) -> str | None:
    config: dict = {"maxOutputTokens": max_tokens}
    if esquema:
        config["responseMimeType"] = "application/json"
        config["responseJsonSchema"] = esquema
    if settings.GEMINI_THINKING:
        config["thinkingConfig"] = {"thinkingLevel": settings.GEMINI_THINKING}
    corpo = {
        "systemInstruction": {"parts": [{"text": sistema}]},
        "contents": [{"role": "user", "parts": [{"text": mensagem}]}],
        "generationConfig": config,
    }
    r = httpx.post(
        GEMINI_URL.format(modelo=settings.GEMINI_MODELO),
        headers={"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"},
        json=corpo,
        timeout=30,
    )
    r.raise_for_status()
    dados = r.json()
    if (dados.get("promptFeedback") or {}).get("blockReason"):
        return None
    candidatos = dados.get("candidates") or []
    if not candidatos:
        return None
    partes = (candidatos[0].get("content") or {}).get("parts") or []
    texto = "".join(p.get("text", "") for p in partes if not p.get("thought"))
    return texto.strip() or None


def _claude(sistema: str, mensagem: str, esquema: dict | None, max_tokens: int) -> str | None:
    import anthropic

    cliente = anthropic.Anthropic(api_key=settings.LLM_API_KEY, timeout=30.0, max_retries=2)
    saida: dict = {"effort": "low"}
    if esquema:
        saida["format"] = {"type": "json_schema", "schema": esquema}
    resposta = cliente.beta.messages.create(
        model=settings.LLM_MODELO,
        max_tokens=max_tokens,
        system=sistema,
        output_config=saida,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": mensagem}],
    )
    if resposta.stop_reason == "refusal":
        return None
    return "\n".join(b.text for b in resposta.content if b.type == "text").strip() or None


def _chamar(sistema: str, mensagem: str, esquema: dict | None = None, max_tokens: int = 2000) -> str | None:
    p = provedor()
    if not p:
        return None
    try:
        return (_gemini if p == "gemini" else _claude)(sistema, mensagem, esquema, max_tokens)
    except Exception as e:  # a IA nunca derruba o app: volta para as regras
        log.warning("IA (%s) indisponível: %s", p, e)
        return None


def _json(texto: str | None) -> dict | None:
    if not texto:
        return None
    try:
        return json.loads(texto[texto.index("{") : texto.rindex("}") + 1])
    except ValueError:
        return None


def classificar_intencao(texto: str) -> dict | None:
    """{'intencao': ..., 'confianca': 0..1} ou None se a IA não estiver ativa."""
    d = _json(_chamar(CLASSIFICADOR, f"Mensagem: {texto}", ESQUEMA_INTENCAO, max_tokens=1000))
    if not d or d.get("intencao") not in INTENCOES:
        return None
    try:
        d["confianca"] = max(0.0, min(1.0, float(d.get("confianca", 0))))
    except (TypeError, ValueError):
        d["confianca"] = 0.0
    return d


def responder_livre(pergunta: str, contexto: dict, publico: str = "colaborador") -> str | None:
    """Resposta de especialista no negócio, com os dados reais da conta como contexto."""
    return _chamar(
        sistema_especialista(publico),
        f"<dados_da_conta>\n{json.dumps(contexto, ensure_ascii=False, default=str)}\n</dados_da_conta>\n\nPergunta: {pergunta}",
        max_tokens=3000,
    )


def classificar_profissao(codigo: str, nome: str) -> dict | None:
    """Classifica uma profissão nova da CBO (rotina diária)."""
    d = _json(
        _chamar(
            "Classifique ocupações da CBO para um app de diárias: nível (ajudante sem experiência, profissional que já "
            "trabalhou na função, especialista técnico/superior com registro), se o preço é negociável e o conselho de "
            "registro exigido (COREN, CRM, CREA...) ou null.",
            f"CBO {codigo}: {nome}",
            ESQUEMA_PROFISSAO,
            max_tokens=1000,
        )
    )
    if not d or d.get("nivel") not in ("ajudante", "profissional", "especialista"):
        return None
    return {"nivel": d["nivel"], "negociavel": bool(d.get("negociavel")), "registro_exigido": d.get("registro_exigido") or None}
