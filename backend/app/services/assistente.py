"""Assistente de conversa do colaborador (seção 17): app e WhatsApp."""
import re
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Contrato, EntregaEpi, Proposta, Usuario, Vaga
from ..utils import agora, brl, normalizar
from . import ai, faq, match, sem_resposta

STATUS_TXT = {
    "aguardando_pix": "aguardando o Pix da empresa",
    "confirmado": "confirmado",
    "em_andamento": "em andamento",
    "concluido": "concluído, aguardando repasse",
    "repassado": "pago",
    "disputa": "em análise",
}

# Ordem = prioridade (segurança primeiro). Palavras com até 4 letras só valem inteiras.
INTENCOES = [
    ("ajuda", [
        "machuq", "acidente", "socorro", "emergencia", "passando mal", "passei mal", "me cortei", "cortei",
        "cai da", "cai de", "cai no chao", "levei um tombo", "assedi", "insegur", "perigos", "ajuda urgente", "torci", "queimei", "escorreg",
        "dor no", "agredi", "agress", "ameac", "mordid", "desmai", "tonta", "tonto", "sangr", "fio solto",
        "extintor", "me bateu", "bateu em mim", "tratando mal",
    ]),
    ("negociacao", [
        "negociando", "negociac", "proposta", "contraproposta", "aceitou o valor", "valor que pedi",
    ]),
    ("kit", ["uniforme", "kit", "bota", "camiseta", "rastreio"]),
    ("recebimento", [
        "recebo", "receber", "recebi ainda", "recebido", "pagamento", "pix", "dinheiro", "repasse", "pago", "pagaram",
        "pagar", "pagou", "ganhei", "entra na minha conta", "cai na conta", "me pagar",
    ]),
    ("bicos", [
        "bico", "bicos", "vaga", "vagas", "trampo", "diaria", "trabalho de", "trabalhar", "servico pra", "servico de",
        "oportunidade", "algo pra fazer", "grana extra", "procuro", "tem servico",
    ]),
    ("saudacao", ["oi", "oii", "ola", "bom dia", "boa tarde", "boa noite", "eai", "e ai", "salve", "opa", "tudo bem", "tudo bom"]),
]

# "Como funciona...?" é dúvida geral (vai para a resposta livre), não um pedido.
DUVIDA_GERAL = [
    " como funciona", " como subo", " como faco", " como mudo", " o que e ", " o que acontece", " posso ", " qual a taxa",
    " que horas", " cobre ", " virar ", " a empresa pode",
]


def _texto_limpo(texto: str) -> str:
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", normalizar(texto))).strip() + " "


def intencoes_por_regra(texto: str) -> list[str]:
    """Todas as intenções cujas palavras-chave aparecem, na ordem de prioridade."""
    t = _texto_limpo(texto)
    achadas = []
    for nome, chaves in INTENCOES:
        for c in chaves:
            # palavras curtas ("oi", "pix") só valem inteiras; as longas valem como trecho
            if (f" {c} " in t) if len(c) <= 4 else (c in t):
                achadas.append(nome)
                break
    # pergunta sobre "como funciona" é dúvida geral, não um pedido
    if any(p in t for p in DUVIDA_GERAL) and "ajuda" not in achadas:
        return []
    # cumprimento junto com um pedido: vale o pedido ("oi, tem bico?")
    if "saudacao" in achadas and len(achadas) > 1:
        achadas.remove("saudacao")
    return achadas


def detectar_regras(texto: str) -> str:
    achadas = intencoes_por_regra(texto)
    return achadas[0] if achadas else "livre"


def detectar(texto: str) -> str:
    """Regras primeiro; a IA (Gemini ou Claude) decide quando as regras não sabem ou ficam em dúvida."""
    achadas = intencoes_por_regra(texto)
    if len(achadas) == 1 or not ai.ativa():
        return achadas[0] if achadas else "livre"
    ia = ai.classificar_intencao(texto)
    if ia and ia["confianca"] >= settings.IA_CONFIANCA_MINIMA:
        return ia["intencao"]
    return achadas[0] if achadas else "livre"


def _bicos(db: Session, u: Usuario, texto: str) -> dict:
    hoje = agora().date()
    alvo = hoje + timedelta(days=1) if "amanha" in normalizar(texto) else None
    q = select(Vaga).where(Vaga.status == "aberta", Vaga.data_inicio >= hoje)
    if alvo:
        q = q.where(Vaga.data_inicio == alvo)
    pontuadas = []
    for v in db.scalars(q).all():
        r = match.avaliar(u, v)
        if r:
            pontuadas.append((r["nota"], v, r))
    pontuadas.sort(key=lambda x: -x[0])
    top = pontuadas[:3]
    if not top:
        return {
            "texto": "Ainda não achei bicos compatíveis com você" + (" para amanhã" if alvo else "") + ". Te aviso assim que aparecer!",
            "botoes": [{"rotulo": "Ver todos os bicos", "acao": "abrir", "valor": "/bicos"}],
        }
    linhas = [
        f"• {v.titulo}: {brl(v.diaria)}/dia, {v.data_inicio.strftime('%d/%m')}"
        + (f", {r['distancia_km']} km" if r["distancia_km"] is not None else "")
        for _, v, r in top
    ]
    return {
        "texto": "Achei esses bicos pra você:\n" + "\n".join(linhas),
        "botoes": [{"rotulo": v.titulo[:24], "acao": "abrir", "valor": f"/vaga/{v.id}"} for _, v, _ in top],
    }


def _recebimento(db: Session, u: Usuario) -> dict:
    cs = db.scalars(
        select(Contrato).where(Contrato.colaborador_id == u.id, Contrato.status.in_(tuple(STATUS_TXT))).order_by(Contrato.id.desc())
    ).all()[:5]
    if not cs:
        return {"texto": "Você ainda não tem bicos com pagamento previsto.", "botoes": [{"rotulo": "Ver bicos perto de mim", "acao": "enviar", "valor": "tem bico pra amanhã?"}]}
    linhas = []
    for c in cs:
        quando = c.repasse_previsto.strftime("%d/%m") if c.repasse_previsto else "após o Pix da empresa"
        if c.status == "repassado":
            quando = f"pago em {c.repasse_feito_em.strftime('%d/%m')}" if c.repasse_feito_em else "pago"
        linhas.append(f"• Bico #{c.id}: {brl(c.liquido_colaborador)} ({STATUS_TXT[c.status]}) · {quando}")
    return {
        "texto": "Seus recebimentos:\n" + "\n".join(linhas) + "\nVocê recebe em até 2 dias úteis depois do Pix da empresa, sempre após o check-out.",
        "botoes": [{"rotulo": "Meus bicos", "acao": "abrir", "valor": "/meus-bicos"}],
    }


def _negociacao(db: Session, u: Usuario) -> dict:
    ps = db.scalars(select(Proposta).where(Proposta.colaborador_id == u.id, Proposta.status == "aberta")).all()
    if not ps:
        return {"texto": "Você não tem negociações abertas.", "botoes": [{"rotulo": "Ver bicos", "acao": "abrir", "valor": "/bicos"}]}
    esperando = sum(1 for p in ps if p.ultima_oferta_por == "empresa")
    return {
        "texto": f"Você tem {len(ps)} negociação(ões) aberta(s); {esperando} esperando sua resposta.",
        "botoes": [{"rotulo": "Abrir negociações", "acao": "abrir", "valor": "/negociacoes"}],
    }


def _kit(db: Session, u: Usuario) -> dict:
    k = db.scalars(select(EntregaEpi).where(EntregaEpi.usuario_id == u.id).order_by(EntregaEpi.id.desc())).first()
    desconto = f" O desconto de {brl(u.kit_saldo)} sai do seu primeiro bico." if u.kit_saldo and u.kit_saldo > 0 else ""
    if not k:
        return {"texto": "Você ainda não pediu seu kit (2 camisetas + bota de segurança)." + desconto, "botoes": [{"rotulo": "Pedir kit", "acao": "abrir", "valor": "/seguranca"}]}
    txt = {"pedido": "Seu kit foi pedido e está sendo separado.", "enviado": f"Seu kit está a caminho. Rastreio: {k.rastreio or '-'}.", "entregue": "Seu kit já foi entregue. Tudo certo!"}[k.status]
    botoes = [{"rotulo": "Recebi meu kit", "acao": "abrir", "valor": "/seguranca"}] if k.status == "enviado" else []
    return {"texto": txt + desconto, "botoes": botoes}


def _contexto(db: Session, u: Usuario) -> dict:
    return {
        "nome": u.nome.split()[0],
        "nivel": u.nivel,
        "reputacao": u.reputacao,
        "bicos_concluidos": u.bicos_concluidos,
        "kit_saldo": str(u.kit_saldo),
        "contratos": [
            {"id": c.id, "status": c.status, "liquido": str(c.liquido_colaborador), "repasse_previsto": c.repasse_previsto}
            for c in db.scalars(select(Contrato).where(Contrato.colaborador_id == u.id).order_by(Contrato.id.desc())).all()[:5]
        ],
    }


def responder(db: Session, u: Usuario, texto: str) -> dict:
    intencao = detectar(texto)
    if intencao == "ajuda":
        r = {
            "texto": "Se for emergência, ligue 192 agora. Depois, registre o que aconteceu que a equipe do seguro é avisada na hora.",
            "botoes": [{"rotulo": "Ligar 192", "acao": "ligar", "valor": "192"}, {"rotulo": "Preciso de ajuda", "acao": "abrir", "valor": "/ajuda"}],
        }
    elif intencao == "bicos":
        r = _bicos(db, u, texto)
    elif intencao == "recebimento":
        r = _recebimento(db, u)
    elif intencao == "negociacao":
        r = _negociacao(db, u)
    elif intencao == "kit":
        r = _kit(db, u)
    elif intencao == "saudacao":
        r = {
            "texto": f"Oi, {u.nome.split()[0]}! Posso te mostrar bicos, pagamentos ou te ajudar com segurança.",
            "botoes": ATALHOS,
        }
    else:
        livre = faq.responder(texto, "colaborador") or ai.responder_livre(texto, _contexto(db, u), "colaborador")
        if livre:
            r = {"texto": livre, "botoes": []}
        else:
            sem_resposta.registrar(db, u, "colaborador", texto)
            r = {"texto": sem_resposta.MENSAGEM, "botoes": ATALHOS, "registrada": True}
    r["intencao"] = intencao
    return r


ATALHOS = [
    {"rotulo": "Ver bicos perto de mim", "acao": "enviar", "valor": "tem bico pra amanhã?"},
    {"rotulo": "Quando eu recebo?", "acao": "enviar", "valor": "quando eu recebo?"},
    {"rotulo": "Preciso de ajuda", "acao": "abrir", "valor": "/ajuda"},
]
