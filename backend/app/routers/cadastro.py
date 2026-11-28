from datetime import date, timedelta

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import serial
from ..config import settings
from ..db import get_db
from ..models import Dispositivo, Documento, Usuario
from ..schemas import CadastroColaborador, CadastroContratante, DefinirSenha
from ..security import criar_token, hash_senha
from ..services import email as email_srv
from ..services import kyc, storage
from ..services.notifications import notificar
from ..utils import agora, so_digitos, token_url, validar_cnpj, validar_cpf

router = APIRouter(prefix="/cadastro", tags=["cadastro"])
BRASILAPI = "https://brasilapi.com.br/api"


def enviar_link_senha(db: Session, u: Usuario) -> str:
    u.status = "aprovado"
    u.token_cadastro = token_url()
    u.token_expira = agora() + timedelta(hours=48)
    link = f"{settings.WEB_URL}/criar-senha/{u.token_cadastro}"
    email_srv.enviar(
        u.email,
        "Seu cadastro foi aprovado!",
        email_srv.html_simples("Cadastro aprovado", f"Oi, {u.nome.split()[0]}! Crie sua senha para começar a pegar bicos. O link vale por 48 horas.", link),
    )
    notificar(db, u, "Cadastro aprovado", "Enviamos um link para seu e-mail para criar a senha.", canais=("whatsapp",))
    return link


def _idade(nasc: date) -> int:
    hoje = agora().date()
    return hoje.year - nasc.year - ((hoje.month, hoje.day) < (nasc.month, nasc.day))


@router.post("/colaborador")
def colaborador(dados: CadastroColaborador, db: Session = Depends(get_db)):
    if not validar_cpf(dados.cpf):
        raise HTTPException(422, "CPF inválido. Confira os números.")
    if _idade(dados.nascimento) < 18:
        raise HTTPException(422, "Para usar o BiKô Aí você precisa ter 18 anos ou mais.")
    email = dados.email.strip().lower()
    cpf = so_digitos(dados.cpf)
    existente = db.scalar(select(Usuario).where((Usuario.email == email) | (Usuario.cpf == cpf)))
    if existente and existente.status not in ("pendente_docs", "reprovado"):
        raise HTTPException(409, "Já existe uma conta com este e-mail ou CPF.")
    u = existente or Usuario(tipo="colaborador", kit_saldo=settings.KIT_PRECO)
    u.nome, u.email, u.cpf = dados.nome.strip(), email, cpf
    u.nascimento, u.whatsapp = dados.nascimento, so_digitos(dados.whatsapp)
    u.cep, u.numero, u.endereco, u.bairro, u.cidade = so_digitos(dados.cep), dados.numero, dados.endereco, dados.bairro, dados.cidade
    u.lat, u.lng, u.raio_km = dados.lat, dados.lng, dados.raio_km
    u.status = "pendente_docs"
    u.motivo_reprovacao = None
    u.token_cadastro = token_url()
    u.token_expira = agora() + timedelta(days=7)
    db.add(u)
    db.commit()
    return {"token": u.token_cadastro, "proximo_passo": "Tire uma selfie e fotos do seu documento (RG ou CNH)."}


@router.post("/{token}/documentos")
async def documentos(
    token: str,
    selfie: UploadFile = File(...),
    doc_frente: UploadFile = File(...),
    doc_verso: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    u = db.scalar(select(Usuario).where(Usuario.token_cadastro == token))
    if not u or u.status not in ("pendente_docs", "reprovado") or (u.token_expira and u.token_expira < agora()):
        raise HTTPException(404, "Link de cadastro inválido ou expirado. Comece de novo.")
    arquivos = {"selfie": await selfie.read(), "doc_frente": await doc_frente.read()}
    if doc_verso:
        arquivos["doc_verso"] = await doc_verso.read()
    nomes = {}
    try:
        for tipo, dados in arquivos.items():
            nomes[tipo] = storage.salvar(dados, f"{tipo}-{u.id}")
    except storage.ArquivoErro as e:
        raise HTTPException(422, str(e))
    res = kyc.analisar_cadastro(u.cpf, arquivos["selfie"], arquivos["doc_frente"], arquivos.get("doc_verso"))
    for tipo, nome in nomes.items():
        db.add(Documento(usuario_id=u.id, tipo=tipo, caminho=nome, resultado_kyc=res if tipo == "selfie" else None))
    u.foto_url = nomes["selfie"]
    if res["decisao"] == "aprovado":
        enviar_link_senha(db, u)
    elif res["decisao"] == "reprovado":
        u.status = "reprovado"
        u.motivo_reprovacao = res["motivo"]
    else:
        u.status = "em_analise"
        for adm in db.scalars(select(Usuario).where(Usuario.tipo == "admin")):
            notificar(db, adm, "Cadastro para analisar", f"{u.nome} enviou selfie e documento.", dados={"usuario_id": u.id}, canais=("app",))
    db.commit()
    return {"status": u.status, "motivo": u.motivo_reprovacao}


@router.get("/{token}/status")
def status(token: str, db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.token_cadastro == token))
    if not u:
        raise HTTPException(404, "Cadastro não encontrado.")
    return {"status": u.status, "motivo": u.motivo_reprovacao, "nome": u.nome.split()[0]}


@router.post("/definir-senha")
def definir_senha(dados: DefinirSenha, db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.token_cadastro == dados.token))
    if not u or u.status != "aprovado" or not u.token_expira or u.token_expira < agora():
        raise HTTPException(400, "Link inválido ou expirado. Peça um novo para a equipe.")
    u.senha_hash = hash_senha(dados.senha)
    u.status = "ativo"
    u.token_cadastro = None
    u.token_expira = None
    db.commit()
    return {"ok": True, "token": criar_token(u), "usuario": serial.usuario(u)}


@router.post("/contratante")
def contratante(dados: CadastroContratante, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    if db.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(409, "Já existe uma conta com este e-mail.")
    u = Usuario(tipo="empresa", pessoa=dados.pessoa, status="ativo")
    if dados.pessoa == "PJ":
        if not dados.cnpj or not validar_cnpj(dados.cnpj):
            raise HTTPException(422, "CNPJ inválido.")
        u.cnpj = so_digitos(dados.cnpj)
        info = _consulta_cnpj(u.cnpj)
        if info and info.get("situacao") and info["situacao"].upper() != "ATIVA":
            raise HTTPException(422, f"CNPJ com situação {info['situacao']} na Receita.")
        if info:
            u.razao_social = info.get("razao_social")
            u.nome_fantasia = info.get("nome_fantasia") or None
    else:
        if not dados.cpf or not validar_cpf(dados.cpf):
            raise HTTPException(422, "CPF inválido.")
        u.cpf = so_digitos(dados.cpf)
    u.nome = dados.nome.strip()
    u.responsavel_cargo = dados.cargo
    u.email = email
    u.whatsapp = so_digitos(dados.whatsapp)
    u.senha_hash = hash_senha(dados.senha)
    u.cep, u.endereco, u.numero, u.bairro = so_digitos(dados.cep), dados.endereco, dados.numero, dados.bairro
    u.cidade, u.uf, u.lat, u.lng = dados.cidade, dados.uf, dados.lat, dados.lng
    u.financeiro_nome = dados.financeiro_nome or dados.nome
    u.financeiro_email = (dados.financeiro_email or email).lower()
    u.financeiro_whatsapp = so_digitos(dados.financeiro_whatsapp or dados.whatsapp)
    u.forma_pagamento_pref = dados.forma_pagamento_pref
    db.add(u)
    db.flush()
    db.add(Dispositivo(usuario_id=u.id, device_id="web", confiavel=True))
    db.commit()
    return {"token": criar_token(u), "usuario": serial.usuario(u)}


def _consulta_cnpj(cnpj: str) -> dict | None:
    try:
        r = httpx.get(f"{BRASILAPI}/cnpj/v1/{cnpj}", timeout=8)
        if r.status_code != 200:
            return None
        d = r.json()
        return {
            "razao_social": d.get("razao_social"),
            "nome_fantasia": d.get("nome_fantasia"),
            "situacao": d.get("descricao_situacao_cadastral"),
            "cep": d.get("cep"),
            "endereco": " ".join(filter(None, [d.get("descricao_tipo_de_logradouro"), d.get("logradouro")])),
            "numero": d.get("numero"),
            "bairro": d.get("bairro"),
            "cidade": d.get("municipio"),
            "uf": d.get("uf"),
        }
    except httpx.HTTPError:
        return None


@router.get("/cnpj/{cnpj}")
def cnpj(cnpj: str):
    c = so_digitos(cnpj)
    if not validar_cnpj(c):
        raise HTTPException(422, "CNPJ inválido.")
    info = _consulta_cnpj(c)
    if not info:
        raise HTTPException(503, "Não foi possível consultar a Receita agora. Preencha os dados à mão.")
    return info


@router.get("/cep/{cep}")
def cep(cep: str):
    c = so_digitos(cep)
    if len(c) != 8:
        raise HTTPException(422, "CEP inválido.")
    try:
        r = httpx.get(f"{BRASILAPI}/cep/v2/{c}", timeout=8)
    except httpx.HTTPError:
        raise HTTPException(503, "Não foi possível consultar o CEP agora.")
    if r.status_code != 200:
        raise HTTPException(404, "CEP não encontrado.")
    d = r.json()
    coords = (d.get("location") or {}).get("coordinates") or {}
    return {
        "cep": c,
        "endereco": d.get("street"),
        "bairro": d.get("neighborhood"),
        "cidade": d.get("city"),
        "uf": d.get("state"),
        "lat": float(coords["latitude"]) if coords.get("latitude") else None,
        "lng": float(coords["longitude"]) if coords.get("longitude") else None,
    }
