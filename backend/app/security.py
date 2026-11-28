"""Senhas, tokens de acesso e permissões."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import Usuario
from .utils import agora

ITERACOES = 240_000
_bearer = HTTPBearer(auto_error=False)


def hash_senha(senha: str) -> str:
    sal = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal.encode(), ITERACOES).hex()
    return f"pbkdf2${ITERACOES}${sal}${h}"


def conferir_senha(senha: str, guardado: str | None) -> bool:
    if not guardado:
        return False
    try:
        _, it, sal, h = guardado.split("$")
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal.encode(), int(it)).hex()
    return hmac.compare_digest(calc, h)


def criar_token(u: Usuario) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.TOKEN_HORAS)
    return jwt.encode({"sub": str(u.id), "tipo": u.tipo, "exp": exp}, settings.SECRET_KEY, algorithm="HS256")


def usuario_atual(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> Usuario:
    if not cred:
        raise HTTPException(401, "Faça login para continuar.")
    try:
        dados = jwt.decode(cred.credentials, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Sessão expirada. Entre de novo.")
    u = db.get(Usuario, int(dados["sub"]))
    if not u or u.status in ("excluido",):
        raise HTTPException(401, "Conta não encontrada.")
    return u


def colaborador(u: Usuario = Depends(usuario_atual)) -> Usuario:
    if u.tipo != "colaborador":
        raise HTTPException(403, "Só para colaboradores.")
    if u.suspenso_ate and u.suspenso_ate > agora():
        raise HTTPException(403, f"Conta suspensa até {u.suspenso_ate.strftime('%d/%m')} por faltas.")
    return u


def empresa(u: Usuario = Depends(usuario_atual)) -> Usuario:
    if u.tipo != "empresa":
        raise HTTPException(403, "Só para contratantes.")
    return u


def admin(u: Usuario = Depends(usuario_atual)) -> Usuario:
    if u.tipo != "admin":
        raise HTTPException(403, "Só para a equipe BiKô Aí.")
    return u
