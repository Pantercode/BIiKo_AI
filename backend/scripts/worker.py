"""Worker de prazos: roda a cada 10 minutos.

- cancela contratos sem Pix no prazo e reabre a vaga
- registra falta de quem não fez check-in até 2 horas após o início
- confirma automaticamente a saída sem resposta em 12 horas
- libera repasses vencidos
- expira propostas paradas há 24 horas

Uso: python -m scripts.worker          (uma vez; ideal para cron)
     python -m scripts.worker --loop   (fica rodando)
"""
import logging
import sys
import time
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal, criar_tabelas
from app.models import Assinatura, Contrato, LogRotina, Proposta
from app.services import ai, contratos, seguranca
from app.services.notifications import notificar
from app.utils import agora

log = logging.getLogger("bikoai.worker")


def rodar(db: Session) -> dict:
    agora_ = agora()
    r = {"sem_pix": 0, "faltas": 0, "saidas_auto": 0, "repasses": 0, "propostas_expiradas": 0}

    for c in db.scalars(select(Contrato).where(Contrato.status == "aguardando_pix", Contrato.prazo_pix < agora_)):
        contratos.cancelar(db, c, "A empresa não pagou o Pix no prazo.")
        r["sem_pix"] += 1

    limite_falta = agora_ - timedelta(hours=settings.FALTA_HORAS)
    for c in db.scalars(select(Contrato).where(Contrato.status == "confirmado", Contrato.inicio_servico < limite_falta)):
        if not c.presencas:
            contratos.registrar_falta(db, c)
            r["faltas"] += 1

    limite_saida = agora_ - timedelta(hours=settings.SAIDA_AUTO_HORAS)
    for a in db.scalars(select(Assinatura).where(Assinatura.momento == "saida", Assinatura.status == "pendente", Assinatura.criada_em < limite_saida)):
        a.status = "automatica"
        a.assinada_em = agora_
        a.responsavel_nome = "Confirmação automática (12h sem resposta)"
        a.hash = seguranca.hash_registro({"assinatura_id": a.id, "contrato": a.contrato_id, "status": "automatica", "em": agora_})
        r["saidas_auto"] += 1
    db.flush()

    for c in db.scalars(select(Contrato).where(Contrato.status == "concluido")):
        if contratos.pode_repassar(db, c):
            contratos.liberar_repasse(db, c)
            r["repasses"] += 1

    for p in db.scalars(select(Proposta).where(Proposta.status == "aberta", Proposta.expira_em < agora_)):
        p.status = "expirada"
        notificar(db, p.colaborador, "Proposta expirada", f"{p.vaga.titulo}: ninguém respondeu em 24 horas.", canais=("app",))
        r["propostas_expiradas"] += 1

    if any(r.values()):
        db.add(LogRotina(rotina="worker", resumo=r))
    db.commit()
    return r


def rotinas_diarias(db: Session, forcar_hora: bool = False) -> None:
    """D-1: uma vez por dia, depois das 03:00, roda os robôs da CBO e do conhecimento.
    forcar_hora=True: chamado por agendador externo no horário certo (ainda roda só uma vez por dia)."""
    agora_ = agora()
    if agora_.hour < settings.CBO_HORA and not forcar_hora:
        return
    inicio_hoje = datetime.combine(agora_.date(), datetime.min.time())
    ja_rodou = db.scalar(select(LogRotina.id).where(LogRotina.rotina.in_(("sync_cbo", "sync_cbo_erro")), LogRotina.executada_em >= inicio_hoje))
    if ja_rodou:
        return
    from scripts import sync_cbo

    try:
        log.info("Robô D-1 da CBO: %s", sync_cbo.executar())
    except Exception as e:  # registra a falha e tenta de novo amanhã (ou rode à mão)
        log.error("Robô D-1 da CBO falhou: %s", e)
        db.add(LogRotina(rotina="sync_cbo_erro", resumo={"erro": str(e)[:500]}))
        db.commit()
    if ai.ativa():
        from scripts import robo_conhecimento

        log.info("Robô de conhecimento: %s rascunho(s)", robo_conhecimento.rascunhar_pendentes())


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    criar_tabelas()
    while True:
        with SessionLocal() as db:
            log.info("Worker: %s", rodar(db))
            if "--loop" in sys.argv or "--diarias" in sys.argv:
                rotinas_diarias(db)
        if "--loop" not in sys.argv:
            break
        time.sleep(600)


if __name__ == "__main__":
    main()
