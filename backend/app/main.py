import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from .config import settings
from .db import SessionLocal, criar_tabelas
from .models import Ocupacao, Treinamento
from .routers import admin, assistente, auth, cadastro, contratos, cron, empresa, ocupacoes, propostas, publico, seguranca, vagas, webhooks

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

if settings.SENTRY_DSN:
    # Monitoramento de erros: Sentry (pago) ou GlitchTip (open source). Sem dados pessoais (LGPD).
    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.AMBIENTE,
        traces_sample_rate=0.1,
        data_collection={"user_info": False, "http_bodies": []},  # CPF, selfies e documentos nunca saem
    )


def preparar_banco() -> None:
    """Cria tabelas e carrega treinamentos e a amostra da CBO na primeira execução."""
    criar_tabelas()
    from scripts.import_cbo import importar_amostra
    from .services.seguranca import carregar_treinamentos

    with SessionLocal() as db:
        if not db.scalar(select(func.count(Treinamento.id))):
            carregar_treinamentos(db)
        if not db.scalar(select(func.count(Ocupacao.codigo))):
            importar_amostra(db)


@asynccontextmanager
async def ciclo(_app: FastAPI):
    preparar_banco()
    yield


app = FastAPI(
    title="BiKô Aí API",
    description="Tem bico? BiKô Aí. API do app do colaborador e do portal das empresas.",
    version="3.1.0",
    lifespan=ciclo,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth, cadastro, ocupacoes, vagas, propostas, contratos, seguranca, assistente, webhooks, publico, empresa, admin, cron):
    app.include_router(r.router)

if settings.MODO_DEV:
    from .routers import dev

    app.include_router(dev.router)


@app.get("/", tags=["saude"])
def saude():
    return {"app": "BiKô Aí", "slogan": "Tem bico? BiKô Aí.", "ok": True}
