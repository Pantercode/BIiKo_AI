"""Fotos e documentos: nunca públicos; só abrem por link temporário assinado (seção 11).

STORAGE=local -> pasta UPLOAD_DIR no servidor (desenvolvimento).
STORAGE=s3    -> qualquer armazenamento compatível com S3: MinIO (Fase 1, open source), Amazon S3,
                 Google Cloud Storage (modo interoperável) ou Cloudflare R2. Links pré-assinados.
"""
import base64
import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path

from ..config import settings

TIPOS_OK = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png", b"RIFF": ".webp"}
MAX_BYTES = 8 * 1024 * 1024


class ArquivoErro(Exception):
    pass


def _pasta() -> Path:
    p = Path(settings.UPLOAD_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _extensao(dados: bytes) -> str:
    for assinatura, ext in TIPOS_OK.items():
        if dados.startswith(assinatura):
            return ext
    raise ArquivoErro("Envie uma foto JPG, PNG ou WEBP.")


TIPO_MIME = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def _s3(publico: bool = False):
    """Cliente S3. 'publico' usa o endereço que o celular enxerga (para os links assinados)."""
    import boto3
    from botocore.config import Config

    endpoint = (settings.S3_PUBLIC_ENDPOINT if publico and settings.S3_PUBLIC_ENDPOINT else settings.S3_ENDPOINT) or None
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=settings.S3_REGION,
        aws_access_key_id=settings.S3_ACCESS_KEY or None,
        aws_secret_access_key=settings.S3_SECRET_KEY or None,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path" if endpoint else "auto"}),
    )


def usa_s3() -> bool:
    return settings.STORAGE == "s3"


def salvar(dados: bytes, prefixo: str) -> str:
    if len(dados) > MAX_BYTES:
        raise ArquivoErro("Foto muito grande (máximo 8 MB).")
    ext = _extensao(dados)
    nome = f"{prefixo}-{secrets.token_hex(12)}{ext}"
    if usa_s3():
        _s3().put_object(Bucket=settings.S3_BUCKET, Key=nome, Body=dados, ContentType=TIPO_MIME[ext])
    else:
        (_pasta() / nome).write_bytes(dados)
    return nome


def salvar_base64(texto: str, prefixo: str) -> str:
    if "," in texto[:100]:
        texto = texto.split(",", 1)[1]
    try:
        dados = base64.b64decode(texto, validate=False)
    except ValueError as e:
        raise ArquivoErro("Imagem inválida.") from e
    return salvar(dados, prefixo)


def _assinar(nome: str, expira: int) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"{nome}:{expira}".encode(), hashlib.sha256).hexdigest()[:32]


def url_assinada(nome: str | None, minutos: int = 15) -> str | None:
    if not nome:
        return None
    if usa_s3():
        return _s3(publico=True).generate_presigned_url(
            "get_object", Params={"Bucket": settings.S3_BUCKET, "Key": nome}, ExpiresIn=minutos * 60
        )
    expira = int(time.time()) + minutos * 60
    return f"{settings.API_URL}/arquivos/{nome}?exp={expira}&sig={_assinar(nome, expira)}"


def caminho_valido(nome: str, exp: int, sig: str) -> Path | None:
    if exp < time.time() or not hmac.compare_digest(_assinar(nome, exp), sig):
        return None
    if os.sep in nome or "/" in nome or ".." in nome:
        return None
    p = _pasta() / nome
    return p if p.exists() else None


def ler(nome: str) -> bytes | None:
    if usa_s3():
        try:
            return _s3().get_object(Bucket=settings.S3_BUCKET, Key=nome)["Body"].read()
        except Exception:
            return None
    p = _pasta() / nome
    return p.read_bytes() if p.exists() else None
