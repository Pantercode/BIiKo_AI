"""Validação das entradas da API."""
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

TURNOS = ("manha", "tarde", "noite", "madrugada")


class Login(BaseModel):
    email: str
    senha: str
    device_id: str = "web"


class Codigo2FA(BaseModel):
    email: str
    device_id: str
    codigo: str


class Registrar(BaseModel):
    """Cadastro rápido (empresa ou desenvolvimento). Colaborador usa /cadastro/colaborador."""
    tipo: Literal["empresa", "colaborador"] = "empresa"
    nome: str = Field(min_length=2)
    email: str
    senha: str = Field(min_length=8)
    whatsapp: str | None = None
    cnpj: str | None = None
    cpf: str | None = None


class PerfilPatch(BaseModel):
    nome: str | None = None
    whatsapp: str | None = None
    raio_km: int | None = Field(default=None, ge=1, le=60)
    turnos: list[str] | None = None
    dias: list[int] | None = None
    aceita_feriados: bool | None = None
    chave_pix: str | None = None
    canais: dict | None = None
    cep: str | None = None
    endereco: str | None = None
    numero: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    lat: float | None = None
    lng: float | None = None

    @field_validator("turnos")
    @classmethod
    def _turnos(cls, v):
        if v is not None and any(t not in TURNOS for t in v):
            raise ValueError("Turno inválido.")
        return v

    @field_validator("dias")
    @classmethod
    def _dias(cls, v):
        if v is not None and any(d not in range(7) for d in v):
            raise ValueError("Dia inválido (0 = segunda ... 6 = domingo).")
        return v


class ProfissaoColab(BaseModel):
    ocupacao_codigo: str
    diaria_minima: Decimal | None = None
    registro_profissional: str | None = None
    experiencia_meses: int = 0


class VagaNova(BaseModel):
    ocupacao_codigo: str
    titulo: str | None = None
    tipo_colaborador: Literal["ajudante", "profissional", "especialista"] = "ajudante"
    experiencia_meses: int = Field(default=0, ge=0)
    requisitos: str | None = None
    atividades: str | None = None
    epi_extra: str | None = None
    endereco: str | None = None
    cidade: str = "Belo Horizonte"
    lat: float | None = None
    lng: float | None = None
    data_inicio: date
    dias: int = Field(default=1, ge=1, le=30)
    hora_inicio: str = Field(default="08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    horas_por_dia: int = Field(default=8, ge=2, le=12)
    pessoas: int = Field(default=1, ge=1, le=100)
    diaria: Decimal = Field(gt=0)
    urgente: bool = False
    atendimento_em_casa: bool = False


class PropostaNova(BaseModel):
    vaga_id: int
    valor: Decimal | None = None
    justificativa: str | None = None


class Contraproposta(BaseModel):
    valor: Decimal
    justificativa: str | None = None


class Pagar(BaseModel):
    forma: Literal["pix", "pix_chave", "cartao", "boleto", "ted"] = "pix"


class Checkin(BaseModel):
    lat: float | None = None
    lng: float | None = None
    selfie: str | None = None  # base64
    fachada: str | None = None  # base64


class Checkout(BaseModel):
    lat: float | None = None
    lng: float | None = None
    foto: str | None = None


class CodigoInicio(BaseModel):
    codigo: str


class Disputa(BaseModel):
    motivo: str = Field(min_length=5)


class Avaliar(BaseModel):
    nota: int = Field(ge=1, le=5)
    comentario: str | None = None


class BonusNovo(BaseModel):
    valor: Decimal = Field(gt=0, le=1000)
    mensagem: str | None = None


class Comprovante(BaseModel):
    imagem: str  # base64


class KitPedido(BaseModel):
    tamanho_camiseta: Literal["PP", "P", "M", "G", "GG", "XG"]
    numero_bota: int = Field(ge=33, le=48)
    endereco_entrega: str = Field(min_length=8)


class QuizResposta(BaseModel):
    resposta: int


class OcorrenciaNova(BaseModel):
    tipo: Literal["acidente", "passei_mal", "assedio", "local_inseguro", "pagamento", "outro"]
    descricao: str = Field(min_length=3)
    gravidade: Literal["baixa", "media", "alta"] = "media"
    contrato_id: int | None = None
    lat: float | None = None
    lng: float | None = None


class Mensagem(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


class CadastroColaborador(BaseModel):
    nome: str = Field(min_length=3)
    cpf: str
    nascimento: date
    email: str
    whatsapp: str
    cep: str
    numero: str
    endereco: str | None = None
    bairro: str | None = None
    cidade: str = "Belo Horizonte"
    lat: float | None = None
    lng: float | None = None
    raio_km: int = Field(default=10, ge=1, le=60)


class DefinirSenha(BaseModel):
    token: str
    senha: str = Field(min_length=8)


class CadastroContratante(BaseModel):
    pessoa: Literal["PJ", "PF"] = "PJ"
    cnpj: str | None = None
    cpf: str | None = None
    nome: str = Field(min_length=2)  # responsável (ou a pessoa física)
    cargo: str | None = None
    email: str
    whatsapp: str
    senha: str = Field(min_length=8)
    cep: str
    endereco: str
    numero: str
    bairro: str | None = None
    cidade: str = "Belo Horizonte"
    uf: str = "MG"
    lat: float | None = None
    lng: float | None = None
    financeiro_nome: str | None = None
    financeiro_email: str | None = None
    financeiro_whatsapp: str | None = None
    forma_pagamento_pref: str | None = "pix"


class ResponsavelNovo(BaseModel):
    nome: str = Field(min_length=2)
    email: str | None = None
    whatsapp: str | None = None
    valida_presenca: bool = True
    financeiro: bool = False


class Validacao(BaseModel):
    nome: str = Field(min_length=3)
    assinatura: str | None = None  # data:image/png;base64
    confirmar: bool = True
    motivo: str | None = None
    horas: float | None = None


class Reprovar(BaseModel):
    motivo: str = Field(min_length=5)


class ProfissaoSugerida(BaseModel):
    nome: str = Field(min_length=3, max_length=120)
    descricao: str | None = Field(default=None, max_length=500)
    confirmar: bool = False  # True = cadastrar mesmo havendo parecidas


class RespostaEquipe(BaseModel):
    resposta: str = Field(min_length=3, max_length=2000)
    ensinar: bool = True  # acrescenta a resposta à base de conhecimento da IA


class KitEnviar(BaseModel):
    rastreio: str | None = None
