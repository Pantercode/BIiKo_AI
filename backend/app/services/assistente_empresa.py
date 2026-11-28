"""Consultor especialista da EMPRESA no portal (desktop e celular): responde com os dados reais da conta."""
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Contrato, Ocupacao, Proposta, Usuario, Vaga
from ..utils import agora, brl, normalizar
from . import ai, faq, pricing, sem_resposta

INTENCOES = [
    ("preco", ["quanto pagar", "quanto pago", "preco", "valor da diaria", "quanto custa", "diaria de", "diaria para", "pagar um", "pagar uma"]),
    ("pagamento",["pagar", "pagamento", "pix", "boleto pendente", "cobranca", "prazo", "vence", "devendo", "pendente"]),
    ("candidatos", ["candidat", "proposta", "quem pediu", "quem quer", "contraproposta", "negociacao aberta", "aguardando"]),
    ("agora", ["trabalhando", "chegou", "check in", "checkin", "presenca", "quem esta", "em andamento", "agora"]),
    ("relatorio", ["gastei", "gasto", "relatorio", "quanto paguei", "total do mes", "esse mes", "este mes", "planilha", "resumo"]),
    ("publicar", ["publicar", "nova vaga", "criar vaga", "anunciar", "preciso de", "contratar"]),
]

ATALHOS = [
    {"rotulo": "O que preciso pagar?", "acao": "enviar", "valor": "tenho pagamento pendente?"},
    {"rotulo": "Candidatos esperando", "acao": "enviar", "valor": "tem candidato esperando resposta?"},
    {"rotulo": "Quanto gastei no mês", "acao": "enviar", "valor": "quanto gastei esse mês?"},
    {"rotulo": "Preço de um cozinheiro", "acao": "enviar", "valor": "quanto pagar a diária de um cozinheiro?"},
]


def detectar(texto: str) -> str:
    t = " " + re.sub(r"[^a-z0-9 ]", " ", normalizar(texto)) + " "
    t = re.sub(r"\s+", " ", t)
    # dúvidas e pedidos de conselho vão para a resposta livre (especialista), não para um atalho pronto
    if any(p in t for p in (" como funciona", " o que e ", " posso ", " qual a regra", " vale a pena", " compensa",
                            " devo ", " o que acha", " voce acha", " me ajuda a decidir", " qual e melhor", " o que e melhor")):
        return "livre"
    for nome, chaves in INTENCOES:
        if any(c in t for c in chaves):
            return nome
    return "livre"


def _ativos(db: Session, u: Usuario, status: tuple[str, ...]) -> list[Contrato]:
    return db.scalars(select(Contrato).where(Contrato.empresa_id == u.id, Contrato.status.in_(status)).order_by(Contrato.prazo_pix)).all()


def _pagamento(db: Session, u: Usuario) -> dict:
    cs = _ativos(db, u, ("aguardando_pix",))
    if not cs:
        return {"texto": "Nenhum pagamento pendente. Tudo em dia!", "botoes": [{"rotulo": "Ver pagamentos", "acao": "abrir", "valor": "/contratos"}]}
    linhas = [f"• Contrato #{c.id} ({c.vaga.titulo}, {c.colaborador.nome.split()[0]}): {brl(c.total_empresa)} até {c.prazo_pix.strftime('%d/%m às %H:%M')}" for c in cs]
    total = sum(c.total_empresa for c in cs)
    return {
        "texto": f"Você tem {len(cs)} pagamento(s) pendente(s), total {brl(total)}:\n" + "\n".join(linhas)
        + "\nSem pagamento no prazo, a contratação é cancelada e o profissional é avisado para não ir. O Pix com QR Code confirma na hora.",
        "botoes": [{"rotulo": "Pagar agora", "acao": "abrir", "valor": "/contratos"}],
    }


def _candidatos(db: Session, u: Usuario) -> dict:
    ps = db.scalars(
        select(Proposta).join(Vaga, Vaga.id == Proposta.vaga_id)
        .where(Vaga.empresa_id == u.id, Proposta.status == "aberta", Proposta.ultima_oferta_por == "colaborador")
    ).all()
    if not ps:
        return {"texto": "Nenhum candidato esperando sua resposta agora.", "botoes": [{"rotulo": "Publicar vaga", "acao": "abrir", "valor": "/publicar"}]}
    linhas = []
    for p in ps:
        dif = p.valor_atual - p.vaga.diaria
        extra = f" ({'+' if dif > 0 else ''}{brl(dif)})" if dif else ""
        just = f' "{p.justificativa}"' if p.justificativa else ""
        linhas.append(f"• {p.vaga.titulo}: {p.colaborador.nome.split()[0]} ({p.colaborador.nivel}) pede {brl(p.valor_atual)}/dia{extra}.{just} Expira {p.expira_em.strftime('%d/%m %H:%M')}.")
    return {
        "texto": f"{len(ps)} candidato(s) esperando você:\n" + "\n".join(linhas),
        "botoes": [{"rotulo": p.vaga.titulo[:22], "acao": "abrir", "valor": f"/vagas/{p.vaga_id}"} for p in ps[:3]],
    }


def _agora(db: Session, u: Usuario) -> dict:
    cs = _ativos(db, u, ("em_andamento",))
    if not cs:
        return {"texto": "Ninguém trabalhando neste momento.", "botoes": []}
    linhas = []
    for c in cs:
        p = c.presencas[-1] if c.presencas else None
        linhas.append(f"• {c.colaborador.nome} em {c.vaga.titulo}" + (f", check-in às {p.checkin_em.strftime('%H:%M')} a {int(p.checkin_distancia_m or 0)} m do local" if p else ""))
    return {
        "texto": "Trabalhando agora:\n" + "\n".join(linhas) + "\nAo terminar, toque em 'Serviço feito, liberar pagamento' para o profissional receber na hora.",
        "botoes": [{"rotulo": "Acompanhar", "acao": "abrir", "valor": "/contratos"}],
    }


def _relatorio(db: Session, u: Usuario) -> dict:
    from ..routers.empresa import _dados

    r = _dados(db, u, agora().strftime("%Y-%m"))
    t = r["totais"]
    return {
        "texto": f"Em {agora().strftime('%m/%Y')}: {r['contratacoes']} contratação(ões), {r['profissionais_diferentes']} profissional(is), "
        f"{r['dias_trabalhados']} dia(s) trabalhado(s) e {r['horas_validadas']} h validadas. Total {brl(t['total'])} "
        f"(diárias {brl(t['diarias'])}, adicionais {brl(t['adicionais'])}, transporte {brl(t['transporte'])}, bônus {brl(t['bonus'])}).",
        "botoes": [{"rotulo": "Abrir relatório", "acao": "abrir", "valor": "/relatorio"}],
    }


def _profissoes_no_texto(db: Session, texto: str) -> list[Ocupacao]:
    """Profissões citadas, da mais provável para a menos (começa com a palavra e tem nome curto primeiro)."""
    palavras = [p for p in re.findall(r"[a-z]{4,}", normalizar(texto)) if p not in {"quanto", "pagar", "diaria", "custa", "preco", "valor", "para", "pago", "urgente"}]
    for p in palavras:
        raiz = p[:-1] if p.endswith("s") else p
        candidatas = db.scalars(select(Ocupacao).where(Ocupacao.ativo.is_(True), Ocupacao.nome_busca.contains(raiz))).all()
        if candidatas:
            return sorted(candidatas, key=lambda o: (not normalizar(o.nome).startswith(raiz), len(o.nome)))
    return []


def _profissao_no_texto(db: Session, texto: str) -> Ocupacao | None:
    achadas = _profissoes_no_texto(db, texto)
    return achadas[0] if achadas else None


def _preco(db: Session, u: Usuario, texto: str) -> dict:
    achadas = _profissoes_no_texto(db, texto)
    oc = achadas[0] if achadas else None
    if not oc:
        return {"texto": "Para qual profissão? Ex.: 'quanto pagar a diária de um cozinheiro?'", "botoes": ATALHOS[3:]}
    urgente = "urgente" in normalizar(texto)
    s = pricing.preco_sugerido(db, oc, u.cidade, urgente)
    modo = "negociável (o profissional pode pedir outro valor, com justificativa)" if oc.negociavel else "preço fixo (quem aceitar primeiro fica com o bico)"
    return {
        "texto": f"{oc.nome}: sugiro {brl(s['sugerido'])} por dia de 8h (faixa {brl(s['minimo'])} a {brl(s['maximo'])}; base: {s['fonte']}"
        f"{', com +15% de urgência' if urgente else ''}). É {modo}. Some os adicionais de noite, fim de semana e feriado, que o portal calcula ao publicar."
        + (f"\nSe for outra função: {', '.join(o.nome for o in achadas[1:4])}." if len(achadas) > 1 else ""),
        "botoes": [{"rotulo": "Publicar vaga", "acao": "abrir", "valor": "/publicar"}]
        + [{"rotulo": o.nome[:28], "acao": "enviar", "valor": f"quanto pagar a diária de {o.nome}?"} for o in achadas[1:3]],
    }


def _contexto(db: Session, u: Usuario) -> dict:
    vagas = db.scalars(select(Vaga).where(Vaga.empresa_id == u.id, Vaga.status == "aberta")).all()
    return {
        "empresa": u.nome_fantasia or u.razao_social or u.nome,
        "cidade": u.cidade,
        "hoje": date.today().isoformat(),
        "vagas_abertas": [{"id": v.id, "titulo": v.titulo, "data": v.data_inicio, "diaria": str(v.diaria), "modo": v.modo_preco} for v in vagas],
        "pagamentos_pendentes": [{"contrato": c.id, "total": str(c.total_empresa), "prazo": c.prazo_pix} for c in _ativos(db, u, ("aguardando_pix",))],
        "trabalhando_agora": [c.id for c in _ativos(db, u, ("em_andamento",))],
    }


def responder(db: Session, u: Usuario, texto: str) -> dict:
    intencao = detectar(texto)
    if intencao == "pagamento":
        r = _pagamento(db, u)
    elif intencao == "candidatos":
        r = _candidatos(db, u)
    elif intencao == "agora":
        r = _agora(db, u)
    elif intencao == "relatorio":
        r = _relatorio(db, u)
    elif intencao == "preco":
        r = _preco(db, u, texto)
    elif intencao == "publicar":
        r = {
            "texto": "Publicar leva 1 minuto, em 3 passos: (1) quem você precisa (profissão, perfil e atividades), (2) quando e onde, "
            "(3) a diária, com sugestão de preço justo. Os profissionais mais compatíveis são avisados na hora. "
            "Dica: publique com antecedência para ter mais candidatos e folga para o Pix.",
            "botoes": [{"rotulo": "Publicar vaga", "acao": "abrir", "valor": "/publicar"}],
        }
    else:
        livre = faq.responder(texto, "empresa") or ai.responder_livre(texto, _contexto(db, u), "empresa")
        if livre:
            r = {"texto": livre, "botoes": []}
        else:
            sem_resposta.registrar(db, u, "empresa", texto)
            r = {"texto": sem_resposta.MENSAGEM, "botoes": ATALHOS, "registrada": True}
    r["intencao"] = intencao
    return r
