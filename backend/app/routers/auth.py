from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import serial
from ..config import settings
from ..db import get_db
from ..models import Dispositivo, FreelancerOcupacao, Ocupacao, Usuario
from ..schemas import Codigo2FA, Login, PerfilPatch, ProfissaoColab, Registrar
from ..security import colaborador, conferir_senha, criar_token, hash_senha, usuario_atual
from ..services import email as email_srv
from ..services import reputacao, whatsapp
from ..utils import agora, codigo_numerico, so_digitos, validar_cnpj, validar_cpf

router = APIRouter(prefix="/auth", tags=["auth"])


def _email(e: str) -> str:
    e = e.strip().lower()
    if "@" not in e or "." not in e.split("@")[-1]:
        raise HTTPException(422, "E-mail inválido.")
    return e


@router.post("/registrar")
def registrar(dados: Registrar, db: Session = Depends(get_db)):
    email = _email(dados.email)
    if db.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(409, "Já existe uma conta com este e-mail.")
    if dados.cnpj and not validar_cnpj(dados.cnpj):
        raise HTTPException(422, "CNPJ inválido.")
    if dados.cpf and not validar_cpf(dados.cpf):
        raise HTTPException(422, "CPF inválido.")
    if dados.tipo == "colaborador" and not settings.MODO_DEV:
        raise HTTPException(400, "Colaboradores se cadastram pelo app, com selfie e documento.")
    u = Usuario(
        tipo=dados.tipo,
        nome=dados.nome.strip(),
        email=email,
        whatsapp=so_digitos(dados.whatsapp) or None,
        senha_hash=hash_senha(dados.senha),
        cnpj=so_digitos(dados.cnpj) or None,
        cpf=so_digitos(dados.cpf) or None,
        pessoa="PJ" if dados.cnpj else "PF",
        status="ativo",
        kit_saldo=settings.KIT_PRECO if dados.tipo == "colaborador" else 0,
    )
    db.add(u)
    db.flush()
    db.add(Dispositivo(usuario_id=u.id, device_id="web", confiavel=True))
    db.commit()
    return {"token": criar_token(u), "usuario": serial.usuario(u)}


def _dispositivo(db: Session, u: Usuario, device_id: str) -> Dispositivo:
    d = db.scalar(select(Dispositivo).where(Dispositivo.usuario_id == u.id, Dispositivo.device_id == device_id))
    if not d:
        d = Dispositivo(usuario_id=u.id, device_id=device_id, confiavel=False)
        db.add(d)
    return d


@router.post("/login")
def login(dados: Login, db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.email == dados.email.strip().lower()))
    if not u or not conferir_senha(dados.senha, u.senha_hash):
        raise HTTPException(401, "E-mail ou senha incorretos.")
    if u.status not in ("ativo", "suspenso"):
        raise HTTPException(403, "Seu cadastro ainda está em análise.")
    d = _dispositivo(db, u, dados.device_id)
    tem_aparelho = db.scalar(select(Dispositivo.id).where(Dispositivo.usuario_id == u.id, Dispositivo.confiavel.is_(True)))
    if settings.LOGIN_2FA and not d.confiavel and tem_aparelho:
        d.codigo = codigo_numerico(6)
        d.codigo_expira = agora() + timedelta(minutes=10)
        d.tentativas = 0
        texto = f"Seu código de acesso ao BiKô Aí é {d.codigo}. Ele vale por 10 minutos. Não passe para ninguém."
        if u.whatsapp:
            whatsapp.enviar_texto(u.whatsapp, texto)
        email_srv.enviar(u.email, "Código de acesso BiKô Aí", email_srv.html_simples("Código de acesso", texto))
        db.commit()
        resp = {"requer_codigo": True, "mensagem": "Enviamos um código de 6 dígitos para seu e-mail e WhatsApp."}
        if settings.MODO_DEV:
            resp["codigo_dev"] = d.codigo
        return resp
    d.confiavel = True
    d.ultimo_acesso = agora()
    db.commit()
    return {"token": criar_token(u), "usuario": serial.usuario(u)}


@router.post("/codigo")
def confirmar_codigo(dados: Codigo2FA, db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.email == dados.email.strip().lower()))
    d = u and db.scalar(select(Dispositivo).where(Dispositivo.usuario_id == u.id, Dispositivo.device_id == dados.device_id))
    if not d or not d.codigo or not d.codigo_expira or d.codigo_expira < agora():
        raise HTTPException(400, "Código expirado. Entre de novo para receber outro.")
    d.tentativas += 1
    if d.tentativas > 5:
        d.codigo = None
        db.commit()
        raise HTTPException(429, "Muitas tentativas. Entre de novo para receber outro código.")
    if dados.codigo.strip() != d.codigo:
        db.commit()
        raise HTTPException(400, "Código incorreto.")
    d.codigo = None
    d.confiavel = True
    d.ultimo_acesso = agora()
    db.commit()
    return {"token": criar_token(u), "usuario": serial.usuario(u)}


@router.get("/eu")
def eu(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    return serial.usuario(u) | {"nota_media": reputacao.nota_media(db, u.id)}


@router.patch("/eu")
def atualizar(dados: PerfilPatch, u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        if campo == "whatsapp":
            valor = so_digitos(valor)
        setattr(u, campo, valor)
    db.commit()
    return serial.usuario(u)


@router.delete("/eu")
def excluir(u: Usuario = Depends(usuario_atual), db: Session = Depends(get_db)):
    """Exclusão de conta dentro do app (exigência da Apple). Anonimiza dados pessoais; contratos ficam para auditoria."""
    u.status = "excluido"
    u.nome = "Conta excluída"
    u.email = f"excluido-{u.id}@bikoai.invalid"
    u.whatsapp = None
    u.cpf = None
    u.senha_hash = None
    u.chave_pix = None
    u.lat = u.lng = None
    u.endereco = u.numero = u.cep = None
    u.foto_url = None
    db.commit()
    return {"ok": True, "mensagem": "Sua conta foi excluída."}


@router.post("/eu/profissoes")
def add_profissao(dados: ProfissaoColab, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    oc = db.get(Ocupacao, dados.ocupacao_codigo)
    if not oc or not oc.ativo:
        raise HTTPException(404, "Profissão não encontrada.")
    if oc.registro_exigido and not dados.registro_profissional:
        raise HTTPException(422, f"Informe seu registro profissional ({oc.registro_exigido}).")
    atual = next((o for o in u.ocupacoes if o.ocupacao_codigo == oc.codigo), None) or FreelancerOcupacao(ocupacao_codigo=oc.codigo)
    atual.diaria_minima = dados.diaria_minima
    atual.registro_profissional = dados.registro_profissional
    atual.experiencia_meses = dados.experiencia_meses
    if atual not in u.ocupacoes:
        u.ocupacoes.append(atual)
    db.commit()
    return serial.usuario(u)


@router.delete("/eu/profissoes/{codigo}")
def del_profissao(codigo: str, u: Usuario = Depends(colaborador), db: Session = Depends(get_db)):
    u.ocupacoes = [o for o in u.ocupacoes if o.ocupacao_codigo != codigo]
    db.commit()
    return serial.usuario(u)
