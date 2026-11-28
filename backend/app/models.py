"""Tabelas do BiKô Aí (seção 21 da documentação)."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .utils import agora

Dinheiro = Numeric(12, 2)


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(20), index=True)  # colaborador | empresa | admin
    nome: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    senha_hash: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="ativo")  # pendente_docs | em_analise | aprovado | reprovado | ativo | suspenso | excluido
    motivo_reprovacao: Mapped[str | None] = mapped_column(Text)
    token_cadastro: Mapped[str | None] = mapped_column(String(64), index=True)
    token_expira: Mapped[datetime | None] = mapped_column(DateTime)

    # Pessoa
    pessoa: Mapped[str] = mapped_column(String(2), default="PF")  # PF | PJ
    cpf: Mapped[str | None] = mapped_column(String(14), index=True)
    cnpj: Mapped[str | None] = mapped_column(String(18), index=True)
    nascimento: Mapped[date | None] = mapped_column(Date)
    razao_social: Mapped[str | None] = mapped_column(String(200))
    nome_fantasia: Mapped[str | None] = mapped_column(String(200))
    responsavel_cargo: Mapped[str | None] = mapped_column(String(80))
    foto_url: Mapped[str | None] = mapped_column(String(300))

    # Endereço e disponibilidade
    cep: Mapped[str | None] = mapped_column(String(9))
    endereco: Mapped[str | None] = mapped_column(String(250))
    numero: Mapped[str | None] = mapped_column(String(20))
    bairro: Mapped[str | None] = mapped_column(String(120))
    cidade: Mapped[str | None] = mapped_column(String(120))
    uf: Mapped[str | None] = mapped_column(String(2))
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    raio_km: Mapped[int] = mapped_column(Integer, default=10)
    turnos: Mapped[list] = mapped_column(JSON, default=lambda: ["manha", "tarde", "noite"])
    dias: Mapped[list] = mapped_column(JSON, default=lambda: [0, 1, 2, 3, 4, 5, 6])
    aceita_feriados: Mapped[bool] = mapped_column(Boolean, default=True)

    # Colaborador
    chave_pix: Mapped[str | None] = mapped_column(String(120))
    tamanho_camiseta: Mapped[str | None] = mapped_column(String(4))
    numero_bota: Mapped[int | None] = mapped_column(Integer)
    termo_aceito_em: Mapped[datetime | None] = mapped_column(DateTime)
    kit_saldo: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal("0"))
    canais: Mapped[dict] = mapped_column(JSON, default=lambda: {"whatsapp": True, "email": True})
    reputacao: Mapped[float] = mapped_column(Float, default=70.0)
    nivel: Mapped[str] = mapped_column(String(12), default="Bronze")
    bicos_concluidos: Mapped[int] = mapped_column(Integer, default=0)
    faltas: Mapped[int] = mapped_column(Integer, default=0)
    cancelamentos: Mapped[int] = mapped_column(Integer, default=0)
    bicos_sem_taxa: Mapped[int] = mapped_column(Integer, default=0)
    suspenso_ate: Mapped[datetime | None] = mapped_column(DateTime)

    # Contratante: financeiro
    financeiro_nome: Mapped[str | None] = mapped_column(String(160))
    financeiro_email: Mapped[str | None] = mapped_column(String(160))
    financeiro_whatsapp: Mapped[str | None] = mapped_column(String(20))
    forma_pagamento_pref: Mapped[str | None] = mapped_column(String(20))

    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    ocupacoes: Mapped[list["FreelancerOcupacao"]] = relationship(back_populates="usuario", cascade="all, delete-orphan")


class CboGrandeGrupo(Base):
    __tablename__ = "cbo_grandes_grupos"
    codigo: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(250))


class Ocupacao(Base):
    __tablename__ = "ocupacoes"
    codigo: Mapped[str] = mapped_column(String(6), primary_key=True)  # CBO (6 dígitos) ou U00001 (cadastrada por usuário)
    nome: Mapped[str] = mapped_column(String(250))
    familia: Mapped[str | None] = mapped_column(String(250))
    nome_busca: Mapped[str] = mapped_column(String(600), index=True)
    grande_grupo: Mapped[int] = mapped_column(Integer)
    origem: Mapped[str] = mapped_column(String(10), default="cbo")  # cbo | usuario
    aprovacao: Mapped[str] = mapped_column(String(10), default="aprovada")  # aprovada | pendente | recusada
    sugerida_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    descricao_sugerida: Mapped[str | None] = mapped_column(Text)
    nivel: Mapped[str] = mapped_column(String(20))  # ajudante | profissional | especialista
    negociavel: Mapped[bool] = mapped_column(Boolean, default=False)
    registro_exigido: Mapped[str | None] = mapped_column(String(20))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    classificado_por: Mapped[str] = mapped_column(String(10), default="regra")  # regra | ia | manual
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class CboCarga(Base):
    """Tabela de staging: TRUNCATE + carga completa a cada execução do robô D-1."""
    __tablename__ = "cbo_carga"
    codigo: Mapped[str] = mapped_column(String(6), primary_key=True)
    nome: Mapped[str] = mapped_column(String(250))
    familia: Mapped[str | None] = mapped_column(String(250))
    fonte: Mapped[str] = mapped_column(String(300))
    carregado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class CboHistorico(Base):
    """Tudo o que mudou na lista de profissões, dia a dia."""
    __tablename__ = "cbo_historico"
    id: Mapped[int] = mapped_column(primary_key=True)
    data_referencia: Mapped[date] = mapped_column(Date, index=True)  # D-1
    codigo: Mapped[str] = mapped_column(String(6), index=True)
    acao: Mapped[str] = mapped_column(String(12))  # nova | alterada | desativada | reativada
    nome_anterior: Mapped[str | None] = mapped_column(String(250))
    nome_novo: Mapped[str | None] = mapped_column(String(250))
    fonte: Mapped[str] = mapped_column(String(300))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class FreelancerOcupacao(Base):
    __tablename__ = "freelancer_ocupacoes"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    ocupacao_codigo: Mapped[str] = mapped_column(ForeignKey("ocupacoes.codigo"))
    diaria_minima: Mapped[Decimal | None] = mapped_column(Dinheiro)
    registro_profissional: Mapped[str | None] = mapped_column(String(40))
    experiencia_meses: Mapped[int] = mapped_column(Integer, default=0)
    usuario: Mapped[Usuario] = relationship(back_populates="ocupacoes")
    ocupacao: Mapped[Ocupacao] = relationship()


class Vaga(Base):
    __tablename__ = "vagas"
    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    ocupacao_codigo: Mapped[str] = mapped_column(ForeignKey("ocupacoes.codigo"))
    titulo: Mapped[str] = mapped_column(String(200))
    tipo_colaborador: Mapped[str] = mapped_column(String(20), default="ajudante")
    experiencia_meses: Mapped[int] = mapped_column(Integer, default=0)
    requisitos: Mapped[str | None] = mapped_column(Text)
    atividades: Mapped[str | None] = mapped_column(Text)
    epi_extra: Mapped[str | None] = mapped_column(Text)
    endereco: Mapped[str | None] = mapped_column(String(250))
    cidade: Mapped[str] = mapped_column(String(120), default="Belo Horizonte", index=True)
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    data_inicio: Mapped[date] = mapped_column(Date)
    dias: Mapped[int] = mapped_column(Integer, default=1)
    hora_inicio: Mapped[str] = mapped_column(String(5), default="08:00")
    horas_por_dia: Mapped[int] = mapped_column(Integer, default=8)
    pessoas: Mapped[int] = mapped_column(Integer, default=1)
    diaria: Mapped[Decimal] = mapped_column(Dinheiro)
    modo_preco: Mapped[str] = mapped_column(String(12), default="fixo")  # fixo | negociavel
    urgente: Mapped[bool] = mapped_column(Boolean, default=False)
    atendimento_em_casa: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(12), default="aberta", index=True)  # aberta | preenchida | cancelada | encerrada
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    empresa: Mapped[Usuario] = relationship(foreign_keys=[empresa_id])
    ocupacao: Mapped[Ocupacao] = relationship()


class Proposta(Base):
    __tablename__ = "propostas"
    id: Mapped[int] = mapped_column(primary_key=True)
    vaga_id: Mapped[int] = mapped_column(ForeignKey("vagas.id"), index=True)
    colaborador_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    valor_atual: Mapped[Decimal] = mapped_column(Dinheiro)
    justificativa: Mapped[str | None] = mapped_column(Text)
    ultima_oferta_por: Mapped[str] = mapped_column(String(12), default="colaborador")
    rodadas_colaborador: Mapped[int] = mapped_column(Integer, default=0)
    rodadas_empresa: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(12), default="aberta", index=True)  # aberta | aceita | recusada | expirada
    expira_em: Mapped[datetime] = mapped_column(DateTime)
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    vaga: Mapped[Vaga] = relationship()
    colaborador: Mapped[Usuario] = relationship(foreign_keys=[colaborador_id])
    lances: Mapped[list["Lance"]] = relationship(back_populates="proposta", order_by="Lance.id", cascade="all, delete-orphan")


class Lance(Base):
    __tablename__ = "lances"
    id: Mapped[int] = mapped_column(primary_key=True)
    proposta_id: Mapped[int] = mapped_column(ForeignKey("propostas.id"), index=True)
    autor: Mapped[str] = mapped_column(String(12))
    valor: Mapped[Decimal] = mapped_column(Dinheiro)
    justificativa: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    proposta: Mapped[Proposta] = relationship(back_populates="lances")


class Contrato(Base):
    __tablename__ = "contratos"
    id: Mapped[int] = mapped_column(primary_key=True)
    vaga_id: Mapped[int] = mapped_column(ForeignKey("vagas.id"), index=True)
    proposta_id: Mapped[int | None] = mapped_column(ForeignKey("propostas.id"))
    colaborador_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)

    diaria: Mapped[Decimal] = mapped_column(Dinheiro)
    dias: Mapped[int] = mapped_column(Integer)
    detalhe_dias: Mapped[list] = mapped_column(JSON, default=list)
    valor_diarias: Mapped[Decimal] = mapped_column(Dinheiro)  # com adicionais
    adicionais: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal("0"))
    transporte: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal("0"))
    bonus_total: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal("0"))
    comissao_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    comissao: Mapped[Decimal] = mapped_column(Dinheiro)
    fee_mode: Mapped[str] = mapped_column(String(12))
    sem_taxa: Mapped[bool] = mapped_column(Boolean, default=False)
    total_empresa: Mapped[Decimal] = mapped_column(Dinheiro)
    liquido_colaborador: Mapped[Decimal] = mapped_column(Dinheiro)
    desconto_kit: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal("0"))

    # aguardando_pix | confirmado | em_andamento | concluido | repassado | cancelado | disputa | falta
    status: Mapped[str] = mapped_column(String(16), default="aguardando_pix", index=True)
    inicio_servico: Mapped[datetime] = mapped_column(DateTime)
    fim_servico: Mapped[datetime] = mapped_column(DateTime)
    prazo_pix: Mapped[datetime] = mapped_column(DateTime)
    forma_pagamento: Mapped[str | None] = mapped_column(String(20))
    cobranca_id: Mapped[str | None] = mapped_column(String(80), index=True)
    cobranca_dados: Mapped[dict | None] = mapped_column(JSON)
    comprovante_url: Mapped[str | None] = mapped_column(String(300))
    pix_pago_em: Mapped[datetime | None] = mapped_column(DateTime)
    repasse_previsto: Mapped[datetime | None] = mapped_column(DateTime)
    repasse_feito_em: Mapped[datetime | None] = mapped_column(DateTime)
    codigo_inicio: Mapped[str | None] = mapped_column(String(4))
    iniciado_com_codigo_em: Mapped[datetime | None] = mapped_column(DateTime)
    seguro_apolice: Mapped[str | None] = mapped_column(String(40))
    motivo_cancelamento: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    vaga: Mapped[Vaga] = relationship()
    colaborador: Mapped[Usuario] = relationship(foreign_keys=[colaborador_id])
    empresa: Mapped[Usuario] = relationship(foreign_keys=[empresa_id])
    presencas: Mapped[list["Presenca"]] = relationship(back_populates="contrato", order_by="Presenca.id")


class Presenca(Base):
    __tablename__ = "presencas"
    id: Mapped[int] = mapped_column(primary_key=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), index=True)
    checkin_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    checkin_lat: Mapped[float | None] = mapped_column(Float)
    checkin_lng: Mapped[float | None] = mapped_column(Float)
    checkin_distancia_m: Mapped[float | None] = mapped_column(Float)
    selfie_url: Mapped[str | None] = mapped_column(String(300))
    fachada_url: Mapped[str | None] = mapped_column(String(300))
    checkout_em: Mapped[datetime | None] = mapped_column(DateTime)
    checkout_lat: Mapped[float | None] = mapped_column(Float)
    checkout_lng: Mapped[float | None] = mapped_column(Float)
    checkout_foto_url: Mapped[str | None] = mapped_column(String(300))
    horas_validadas: Mapped[float | None] = mapped_column(Float)
    contrato: Mapped[Contrato] = relationship(back_populates="presencas")


class Treinamento(Base):
    __tablename__ = "treinamentos"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    titulo: Mapped[str] = mapped_column(String(120))
    cartoes: Mapped[list] = mapped_column(JSON)
    pergunta: Mapped[str] = mapped_column(Text)
    opcoes: Mapped[list] = mapped_column(JSON)
    resposta: Mapped[int] = mapped_column(Integer)
    duracao_min: Mapped[int] = mapped_column(Integer, default=2)
    obrigatorio: Mapped[bool] = mapped_column(Boolean, default=True)
    ordem: Mapped[int] = mapped_column(Integer, default=0)


class TreinamentoConcluido(Base):
    __tablename__ = "treinamentos_concluidos"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    treinamento_id: Mapped[str] = mapped_column(ForeignKey("treinamentos.id"))
    nota: Mapped[int] = mapped_column(Integer, default=100)
    concluido_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class EntregaEpi(Base):
    __tablename__ = "entregas_epi"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    itens: Mapped[list] = mapped_column(JSON)
    tamanho_camiseta: Mapped[str] = mapped_column(String(4))
    numero_bota: Mapped[int] = mapped_column(Integer)
    endereco_entrega: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(12), default="pedido")  # pedido | enviado | entregue
    rastreio: Mapped[str | None] = mapped_column(String(60))
    pedido_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    enviado_em: Mapped[datetime | None] = mapped_column(DateTime)
    recebido_em: Mapped[datetime | None] = mapped_column(DateTime)
    recebido_ip: Mapped[str | None] = mapped_column(String(60))
    recebido_navegador: Mapped[str | None] = mapped_column(String(300))
    usuario: Mapped[Usuario] = relationship()


class Ocorrencia(Base):
    __tablename__ = "ocorrencias"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    contrato_id: Mapped[int | None] = mapped_column(ForeignKey("contratos.id"))
    tipo: Mapped[str] = mapped_column(String(20))  # acidente | passei_mal | assedio | local_inseguro | pagamento | outro
    gravidade: Mapped[str] = mapped_column(String(10), default="media")  # baixa | media | alta
    descricao: Mapped[str] = mapped_column(Text)
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="aberta")  # aberta | em_atendimento | resolvida
    seguro_acionado: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    usuario: Mapped[Usuario] = relationship()


class Documento(Base):
    __tablename__ = "documentos"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(16))  # selfie | doc_frente | doc_verso | comprovante
    caminho: Mapped[str] = mapped_column(String(300))
    resultado_kyc: Mapped[dict | None] = mapped_column(JSON)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Responsavel(Base):
    __tablename__ = "responsaveis"
    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    nome: Mapped[str] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(160))
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    valida_presenca: Mapped[bool] = mapped_column(Boolean, default=True)
    financeiro: Mapped[bool] = mapped_column(Boolean, default=False)


class Assinatura(Base):
    __tablename__ = "assinaturas"
    id: Mapped[int] = mapped_column(primary_key=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), index=True)
    presenca_id: Mapped[int] = mapped_column(ForeignKey("presencas.id"))
    momento: Mapped[str] = mapped_column(String(8))  # chegada | saida
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(12), default="pendente")  # pendente | confirmada | recusada | automatica
    responsavel_nome: Mapped[str | None] = mapped_column(String(160))
    imagem: Mapped[str | None] = mapped_column(Text)  # data:image/png;base64,...
    horas_confirmadas: Mapped[float | None] = mapped_column(Float)
    motivo_recusa: Mapped[str | None] = mapped_column(Text)
    ip: Mapped[str | None] = mapped_column(String(60))
    navegador: Mapped[str | None] = mapped_column(String(300))
    hash: Mapped[str | None] = mapped_column(String(64))
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    assinada_em: Mapped[datetime | None] = mapped_column(DateTime)
    contrato: Mapped[Contrato] = relationship()
    presenca: Mapped[Presenca] = relationship()


class Bonus(Base):
    __tablename__ = "bonus"
    id: Mapped[int] = mapped_column(primary_key=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), index=True)
    valor: Mapped[Decimal] = mapped_column(Dinheiro)
    mensagem: Mapped[str | None] = mapped_column(String(200))
    pago: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Dispositivo(Base):
    __tablename__ = "dispositivos"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    device_id: Mapped[str] = mapped_column(String(120))
    confiavel: Mapped[bool] = mapped_column(Boolean, default=False)
    codigo: Mapped[str | None] = mapped_column(String(6))
    codigo_expira: Mapped[datetime | None] = mapped_column(DateTime)
    tentativas: Mapped[int] = mapped_column(Integer, default=0)
    ultimo_acesso: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Avaliacao(Base):
    __tablename__ = "avaliacoes"
    id: Mapped[int] = mapped_column(primary_key=True)
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contratos.id"), index=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    avaliado_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    nota: Mapped[int] = mapped_column(Integer)
    comentario: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Notificacao(Base):
    __tablename__ = "notificacoes"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), index=True)
    destino: Mapped[str | None] = mapped_column(String(160))
    canal: Mapped[str] = mapped_column(String(10))  # app | whatsapp | email
    titulo: Mapped[str] = mapped_column(String(200))
    mensagem: Mapped[str] = mapped_column(Text)
    dados: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default="enviada")  # enviada | falhou | simulada
    lida: Mapped[bool] = mapped_column(Boolean, default=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class PerguntaAssistente(Base):
    """Perguntas que o assistente não conseguiu responder com segurança: a equipe responde e melhora a base."""
    __tablename__ = "perguntas_assistente"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), index=True)
    publico: Mapped[str] = mapped_column(String(12))  # colaborador | empresa
    texto: Mapped[str] = mapped_column(Text)
    resposta_sugerida: Mapped[str | None] = mapped_column(Text)  # rascunho do robô, aguarda aprovação
    resposta_equipe: Mapped[str | None] = mapped_column(Text)
    resolvida: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    ensinada: Mapped[bool] = mapped_column(Boolean, default=False)  # entra na base de conhecimento da IA
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    usuario: Mapped[Usuario] = relationship()


class LogRotina(Base):
    __tablename__ = "log_rotinas"
    id: Mapped[int] = mapped_column(primary_key=True)
    rotina: Mapped[str] = mapped_column(String(40))
    resumo: Mapped[dict] = mapped_column(JSON)
    executada_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
