"""Configurações do BiKô Aí. Tudo pode ser trocado por variável de ambiente (veja .env.example)."""
import os
from decimal import Decimal
from pathlib import Path


def _carregar_env() -> None:
    """Lê backend/.env (se existir) sem sobrescrever variáveis já definidas no sistema."""
    arquivo = Path(__file__).resolve().parent.parent / ".env"
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_carregar_env()


def _env(nome: str, padrao: str = "") -> str:
    return os.getenv(nome, padrao)


def _bool(nome: str, padrao: bool) -> bool:
    return os.getenv(nome, str(padrao)).strip().lower() in ("1", "true", "yes", "sim", "on")


def _dec(nome: str, padrao: str) -> Decimal:
    return Decimal(os.getenv(nome, padrao))


class Settings:
    def __init__(self) -> None:
        # Infra
        self.DATABASE_URL = _env("DATABASE_URL", "sqlite:///./bikoai.db")
        self.SECRET_KEY = _env("SECRET_KEY", "dev-troque-esta-chave-em-producao-0123456789")
        self.TOKEN_HORAS = int(_env("TOKEN_HORAS", "720"))
        self.CORS_ORIGINS = _env("CORS_ORIGINS", "*")
        self.API_URL = _env("API_URL", "http://localhost:8000")
        self.WEB_URL = _env("WEB_URL", "http://localhost:5173")
        self.UPLOAD_DIR = _env("UPLOAD_DIR", "uploads")
        # Arquivos: local | s3 (MinIO, Amazon S3, GCS interoperável, Cloudflare R2)
        self.STORAGE = _env("STORAGE", "local")
        self.S3_ENDPOINT = _env("S3_ENDPOINT")  # vazio = Amazon S3; MinIO: http://minio:9000
        self.S3_PUBLIC_ENDPOINT = _env("S3_PUBLIC_ENDPOINT")  # endereço que o celular acessa (links assinados)
        self.S3_BUCKET = _env("S3_BUCKET", "bikoai-privado")
        self.S3_REGION = _env("S3_REGION", "sa-east-1")
        self.S3_ACCESS_KEY = _env("S3_ACCESS_KEY")
        self.S3_SECRET_KEY = _env("S3_SECRET_KEY")
        # Erros: Sentry (pago) ou GlitchTip (open source, mesmo protocolo)
        self.SENTRY_DSN = _env("SENTRY_DSN")
        self.AMBIENTE = _env("AMBIENTE", "desenvolvimento")  # desenvolvimento | homologacao | producao
        self.MODO_DEV = _bool("MODO_DEV", True)
        self.FUSO = _env("FUSO", "America/Sao_Paulo")

        # Dinheiro
        self.COMISSAO_PCT = _dec("COMISSAO_PCT", "12")
        self.FEE_MODE = _env("FEE_MODE", "descontada")  # descontada | acrescida
        self.KIT_PRECO = _dec("KIT_PRECO", "40")
        self.BICOS_FIDELIDADE = int(_env("BICOS_FIDELIDADE", "100"))
        self.BICOS_SEM_TAXA_GANHOS = int(_env("BICOS_SEM_TAXA_GANHOS", "4"))

        # Prazos
        self.FERIADOS_LOCAIS = _env("FERIADOS_LOCAIS", "15/08,08/12")  # padrão BH
        self.PIX_HORAS_ANTES = int(_env("PIX_HORAS_ANTES", "2"))
        self.REPASSE_DIAS_UTEIS = int(_env("REPASSE_DIAS_UTEIS", "2"))
        self.SAIDA_AUTO_HORAS = int(_env("SAIDA_AUTO_HORAS", "12"))
        self.FALTA_HORAS = int(_env("FALTA_HORAS", "2"))

        # Adicionais (%)
        self.ADICIONAL_NOTURNO = _dec("ADICIONAL_NOTURNO", "20")
        self.ADICIONAL_SABADO = _dec("ADICIONAL_SABADO", "10")
        self.ADICIONAL_DOMINGO = _dec("ADICIONAL_DOMINGO", "25")
        self.ADICIONAL_FERIADO = _dec("ADICIONAL_FERIADO", "50")

        # Transporte
        self.TARIFA_ONIBUS = _dec("TARIFA_ONIBUS", "6.25")
        self.TRANSPORTE_LIMITE_KM = _dec("TRANSPORTE_LIMITE_KM", "15")
        self.CORRIDA_BASE = _dec("CORRIDA_BASE", "5.00")
        self.CORRIDA_POR_KM = _dec("CORRIDA_POR_KM", "2.20")
        self.TETO_TRANSPORTE_DIA = _dec("TETO_TRANSPORTE_DIA", "80")

        # Segurança
        self.CERCA_METROS = int(_env("CERCA_METROS", "300"))
        self.LOGIN_2FA = _bool("LOGIN_2FA", True)
        self.KYC_MODO = _env("KYC_MODO", "manual")  # manual | provedor
        self.KYC_API_URL = _env("KYC_API_URL")
        self.KYC_API_KEY = _env("KYC_API_KEY")

        # Pagamentos
        self.PAGAMENTOS_PROVEDOR = _env("PAGAMENTOS_PROVEDOR", "fake")  # fake | asaas
        self.ASAAS_API_KEY = _env("ASAAS_API_KEY")
        self.ASAAS_URL = _env("ASAAS_URL", "https://sandbox.asaas.com/api/v3")
        self.PIX_CHAVE = _env("PIX_CHAVE", "pix@bikoai.com.br")
        self.PIX_NOME = _env("PIX_NOME", "BIKO AI")
        self.PIX_CIDADE = _env("PIX_CIDADE", "BELO HORIZONTE")
        self.TED_DADOS = _env("TED_DADOS", "Banco 000 · Agência 0001 · Conta 12345-6 · BiKô Aí Ltda")
        self.WEBHOOK_SECRET = _env("WEBHOOK_SECRET", "dev-webhook")

        # Canais
        self.WHATSAPP_TOKEN = _env("WHATSAPP_TOKEN")
        self.WHATSAPP_PHONE_ID = _env("WHATSAPP_PHONE_ID")
        self.WHATSAPP_VERIFY_TOKEN = _env("WHATSAPP_VERIFY_TOKEN", "bikoai-verify")
        self.WHATSAPP_TEMPLATE_OFERTA = _env("WHATSAPP_TEMPLATE_OFERTA", "oferta_bico")
        self.EMAIL_PROVEDOR = _env("EMAIL_PROVEDOR", "console")  # console | resend | ses
        self.SES_REGION = _env("SES_REGION", "sa-east-1")
        self.RESEND_API_KEY = _env("RESEND_API_KEY")
        self.EMAIL_FROM = _env("EMAIL_FROM", "BiKô Aí <nao-responda@bikoai.com.br>")
        self.EMAIL_SEGURO = _env("EMAIL_SEGURO", "seguro@bikoai.com.br")

        # IA (opcional). LLM_PROVEDOR: auto | gemini | claude | nenhum
        self.LLM_PROVEDOR = _env("LLM_PROVEDOR", "auto")
        self.GEMINI_API_KEY = _env("GEMINI_API_KEY")
        self.GEMINI_MODELO = _env("GEMINI_MODELO", "gemini-3.5-flash-lite")
        self.GEMINI_THINKING = _env("GEMINI_THINKING", "LOW")  # MINIMAL | LOW | MEDIUM | HIGH | vazio
        self.LLM_API_KEY = _env("LLM_API_KEY")  # chave da API do Claude
        self.LLM_MODELO = _env("LLM_MODELO", "claude-opus-5-5")
        self.IA_CONFIANCA_MINIMA = float(_env("IA_CONFIANCA_MINIMA", "0.6"))

        # CBO
        self.CBO_URL = _env("CBO_URL")
        self.CBO_HORA = int(_env("CBO_HORA", "3"))  # robô D-1 roda a partir desta hora
        self.CRON_SECRET = _env("CRON_SECRET")  # protege /cron/* (Vercel Cron, GitHub Actions)

    @property
    def feriados_locais(self) -> list[tuple[int, int]]:
        saida = []
        for item in self.FERIADOS_LOCAIS.split(","):
            item = item.strip()
            if item:
                d, m = item.split("/")
                saida.append((int(d), int(m)))
        return saida


settings = Settings()
