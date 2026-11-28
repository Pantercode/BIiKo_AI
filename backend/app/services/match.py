"""Match entre vaga e colaborador e disparo dos avisos de boas oportunidades (seções 17 e 19)."""
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Usuario, Vaga
from ..utils import agora, brl, distancia_km
from . import reputacao
from .dias_uteis import eh_feriado

NOTA_MINIMA = 50
MAX_AVISOS = 30


def turno_da_hora(hora: str) -> str:
    h = int(hora.split(":")[0])
    if 5 <= h < 12:
        return "manha"
    if 12 <= h < 18:
        return "tarde"
    if 18 <= h < 24:
        return "noite"
    return "madrugada"


def disponivel(u: Usuario, vaga: Vaga) -> bool:
    if turno_da_hora(vaga.hora_inicio) not in (u.turnos or []):
        return False
    if eh_feriado(vaga.data_inicio) and not u.aceita_feriados:
        return False
    return vaga.data_inicio.weekday() in (u.dias or [])


def avaliar(u: Usuario, vaga: Vaga) -> dict | None:
    """Retorna a pontuação (0 a 100) ou None se o colaborador não é apto."""
    if u.tipo != "colaborador" or u.status != "ativo":
        return None
    if u.suspenso_ate and u.suspenso_ate > agora():
        return None
    dist = distancia_km(u.lat, u.lng, vaga.lat, vaga.lng)
    if dist is not None and dist > u.raio_km:
        return None
    if not disponivel(u, vaga):
        return None
    ocup = next((o for o in u.ocupacoes if o.ocupacao_codigo == vaga.ocupacao_codigo), None)
    if vaga.tipo_colaborador != "ajudante" and not ocup:
        return None
    if vaga.ocupacao and vaga.ocupacao.registro_exigido and not (ocup and ocup.registro_profissional):
        return None
    if ocup and ocup.diaria_minima and Decimal(ocup.diaria_minima) > Decimal(vaga.diaria):
        return None
    if ocup and ocup.experiencia_meses < (vaga.experiencia_meses or 0):
        return None

    p_prof = 40 if ocup else 15
    p_rep = 35 * (u.reputacao / 100)
    p_dist = 25 * (1 - (dist / max(u.raio_km, 1))) if dist is not None else 12
    nota = round(p_prof + p_rep + p_dist, 1)
    if u.reputacao < 50:
        nota -= 15  # fim da fila
    return {"nota": nota, "distancia_km": round(dist, 1) if dist is not None else None}


def ranquear(db: Session, vaga: Vaga) -> list[tuple[Usuario, dict]]:
    from .seguranca import status as checklist

    candidatos = db.scalars(select(Usuario).where(Usuario.tipo == "colaborador", Usuario.status == "ativo")).all()
    aptos = []
    for u in candidatos:
        r = avaliar(u, vaga)
        # só recebe oferta quem já está liberado: termo, treinamentos de segurança e boas práticas, kit e Pix
        if r and r["nota"] >= NOTA_MINIMA and checklist(db, u)["pode_candidatar"]:
            aptos.append((u, r))
    aptos.sort(key=lambda x: (reputacao.fila_prioridade(x[0].nivel), -x[1]["nota"]))
    return aptos


def avisar_boas_oportunidades(db: Session, vaga: Vaga) -> int:
    from .notifications import notificar

    aptos = ranquear(db, vaga)[:MAX_AVISOS]
    for u, r in aptos:
        dist = f" a {r['distancia_km']} km de você" if r["distancia_km"] is not None else ""
        notificar(
            db,
            u,
            "Bico perto de você",
            f"{vaga.titulo}{dist}: {brl(vaga.diaria)}/dia em {vaga.data_inicio.strftime('%d/%m')}. "
            f"Responda ACEITO {vaga.id} ou abra o app.",
            dados={"vaga_id": vaga.id, "tipo": "oferta"},
            template="oferta",
        )
    return len(aptos)
