"""Transforma os modelos em JSON para os apps."""
from decimal import Decimal

from .models import Contrato, Proposta, Usuario, Vaga
from .services import storage
from .utils import agora

ETAPAS = ["contratado", "pago", "no_local", "concluido", "repassado"]
ETAPA_POR_STATUS = {
    "aguardando_pix": 0,
    "confirmado": 1,
    "em_andamento": 2,
    "concluido": 3,
    "disputa": 3,
    "repassado": 4,
}


def usuario(u: Usuario, completo: bool = True) -> dict:
    base = {
        "id": u.id,
        "tipo": u.tipo,
        "nome": u.nome,
        "status": u.status,
        "nivel": u.nivel,
        "reputacao": u.reputacao,
        "bicos_concluidos": u.bicos_concluidos,
        "foto_url": storage.url_assinada(u.foto_url),
    }
    if not completo:
        return base
    return {
        **base,
        "email": u.email,
        "whatsapp": u.whatsapp,
        "pessoa": u.pessoa,
        "cnpj": u.cnpj,
        "razao_social": u.razao_social,
        "nome_fantasia": u.nome_fantasia,
        "cidade": u.cidade,
        "cep": u.cep,
        "endereco": u.endereco,
        "numero": u.numero,
        "lat": u.lat,
        "lng": u.lng,
        "raio_km": u.raio_km,
        "turnos": u.turnos,
        "dias": u.dias,
        "aceita_feriados": u.aceita_feriados,
        "chave_pix": u.chave_pix,
        "canais": u.canais,
        "kit_saldo": u.kit_saldo,
        "faltas": u.faltas,
        "bicos_sem_taxa": u.bicos_sem_taxa,
        "faltam_para_fidelidade": 100 - (u.bicos_concluidos % 100),
        "suspenso_ate": u.suspenso_ate,
        "profissoes": [
            {
                "ocupacao_codigo": o.ocupacao_codigo,
                "nome": o.ocupacao.nome if o.ocupacao else None,
                "diaria_minima": o.diaria_minima,
                "registro_profissional": o.registro_profissional,
                "experiencia_meses": o.experiencia_meses,
            }
            for o in u.ocupacoes
        ],
    }


def nome_empresa(u: Usuario) -> str:
    return u.nome_fantasia or u.razao_social or u.nome


def vaga(v: Vaga, extra: dict | None = None) -> dict:
    return {
        "id": v.id,
        "titulo": v.titulo,
        "ocupacao_codigo": v.ocupacao_codigo,
        "ocupacao": v.ocupacao.nome if v.ocupacao else None,
        "empresa": nome_empresa(v.empresa) if v.empresa else None,
        "tipo_colaborador": v.tipo_colaborador,
        "experiencia_meses": v.experiencia_meses,
        "requisitos": v.requisitos,
        "atividades": v.atividades,
        "epi_extra": v.epi_extra,
        "endereco": v.endereco,
        "cidade": v.cidade,
        "lat": v.lat,
        "lng": v.lng,
        "data_inicio": v.data_inicio,
        "dias": v.dias,
        "hora_inicio": v.hora_inicio,
        "horas_por_dia": v.horas_por_dia,
        "pessoas": v.pessoas,
        "diaria": v.diaria,
        "modo_preco": v.modo_preco,
        "negociavel": v.modo_preco == "negociavel",
        "urgente": v.urgente,
        "atendimento_em_casa": v.atendimento_em_casa,
        "status": v.status,
        "registro_exigido": v.ocupacao.registro_exigido if v.ocupacao else None,
        "criada_em": v.criada_em,
        **(extra or {}),
    }


def proposta(p: Proposta, visao: str) -> dict:
    anunciado = Decimal(p.vaga.diaria)
    return {
        "id": p.id,
        "vaga_id": p.vaga_id,
        "vaga": p.vaga.titulo,
        "diaria_anunciada": anunciado,
        "valor_atual": p.valor_atual,
        "diferenca": Decimal(p.valor_atual) - anunciado,
        "justificativa": p.justificativa,
        "status": p.status,
        "ultima_oferta_por": p.ultima_oferta_por,
        "sua_vez": p.status == "aberta" and p.ultima_oferta_por != visao,
        "rodadas_restantes": 3 - (p.rodadas_colaborador if visao == "colaborador" else p.rodadas_empresa),
        "expira_em": p.expira_em,
        "colaborador": usuario(p.colaborador, completo=False) if visao == "empresa" else None,
        "lances": [{"autor": l.autor, "valor": l.valor, "justificativa": l.justificativa, "em": l.criado_em} for l in p.lances],
    }


def contrato(c: Contrato, visao: str) -> dict:
    etapa = ETAPA_POR_STATUS.get(c.status, -1)
    pres = c.presencas[-1] if c.presencas else None
    dados = {
        "id": c.id,
        "vaga_id": c.vaga_id,
        "vaga": c.vaga.titulo,
        "endereco": c.vaga.endereco,
        "lat": c.vaga.lat,
        "lng": c.vaga.lng,
        "status": c.status,
        "etapa": etapa,
        "etapas": ETAPAS,
        "diaria": c.diaria,
        "dias": c.dias,
        "horas_por_dia": c.vaga.horas_por_dia,
        "detalhe_dias": c.detalhe_dias,
        "valor_diarias": c.valor_diarias,
        "adicionais": c.adicionais,
        "transporte": c.transporte,
        "bonus_total": c.bonus_total,
        "inicio_servico": c.inicio_servico,
        "fim_servico": c.fim_servico,
        "prazo_pix": c.prazo_pix,
        "segundos_para_pix": max(0, int((c.prazo_pix - agora()).total_seconds())) if c.status == "aguardando_pix" else None,
        "pix_pago_em": c.pix_pago_em,
        "repasse_previsto": c.repasse_previsto,
        "repasse_feito_em": c.repasse_feito_em,
        "seguro_apolice": c.seguro_apolice,
        "atendimento_em_casa": c.vaga.atendimento_em_casa,
        "presenca": {
            "checkin_em": pres.checkin_em,
            "checkout_em": pres.checkout_em,
            "distancia_m": pres.checkin_distancia_m,
        }
        if pres
        else None,
        "presencas": len(c.presencas),
        "motivo_cancelamento": c.motivo_cancelamento,
    }
    if visao == "empresa":
        dados.update(
            {
                "total_empresa": c.total_empresa,
                "comissao": c.comissao if c.fee_mode == "acrescida" else None,
                "forma_pagamento": c.forma_pagamento,
                "cobranca": c.cobranca_dados,
                "codigo_inicio": c.codigo_inicio,
                "colaborador": usuario(c.colaborador, completo=False),
            }
        )
    else:
        dados.update(
            {
                "empresa": nome_empresa(c.empresa),
                "comissao": c.comissao,
                "comissao_pct": c.comissao_pct,
                "sem_taxa": c.sem_taxa,
                "desconto_kit": c.desconto_kit,
                "liquido_colaborador": c.liquido_colaborador,
                "epi_extra": c.vaga.epi_extra,
            }
        )
    return dados
