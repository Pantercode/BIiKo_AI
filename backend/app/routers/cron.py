"""Rotinas disparadas por agendador externo (Vercel Cron, GitHub Actions, cron-job.org...).

Para hospedagens sem processo contínuo (como a Vercel), o worker vira duas chamadas HTTP:
  GET /cron/worker   a cada 10 minutos: Pix vencido, faltas, saídas automáticas, repasses, propostas
  GET /cron/diarias  1 vez por dia (03:00 de Brasília): robô D-1 da CBO e robô de conhecimento
Protegidas pelo cabeçalho  Authorization: Bearer <CRON_SECRET>  (é o que a Vercel envia).
"""
import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db

router = APIRouter(prefix="/cron", tags=["rotinas agendadas"])


def _autorizado(authorization: str | None = Header(default=None)) -> None:
    if not settings.CRON_SECRET:
        raise HTTPException(503, "Defina CRON_SECRET para habilitar as rotinas por HTTP.")
    if not authorization or not hmac.compare_digest(authorization, f"Bearer {settings.CRON_SECRET}"):
        raise HTTPException(401, "Não autorizado.")


@router.get("/worker", dependencies=[Depends(_autorizado)])
def worker(db: Session = Depends(get_db)):
    from scripts.worker import rodar

    return {"ok": True, "resumo": rodar(db)}


@router.get("/diarias", dependencies=[Depends(_autorizado)])
def diarias(db: Session = Depends(get_db)):
    from scripts.worker import rotinas_diarias

    rotinas_diarias(db, forcar_hora=True)
    return {"ok": True}
