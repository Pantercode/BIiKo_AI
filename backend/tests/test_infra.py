"""Integrações de infraestrutura: armazenamento S3 (MinIO/AWS/GCS/R2) e monitoramento de erros."""
from app.config import settings
from app.services import storage
from tests.conftest import PNG


class S3Falso:
    def __init__(self):
        self.objetos = {}

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objetos[(Bucket, Key)] = (Body, ContentType)

    def get_object(self, Bucket, Key):
        import io

        return {"Body": io.BytesIO(self.objetos[(Bucket, Key)][0])}

    def generate_presigned_url(self, op, Params, ExpiresIn):
        return f"https://arquivos.exemplo/{Params['Bucket']}/{Params['Key']}?X-Amz-Expires={ExpiresIn}"


def test_fotos_no_s3_com_link_assinado(monkeypatch):
    falso = S3Falso()
    monkeypatch.setattr(settings, "STORAGE", "s3")
    monkeypatch.setattr(settings, "S3_BUCKET", "bikoai-privado")
    monkeypatch.setattr(storage, "_s3", lambda publico=False: falso)
    nome = storage.salvar(PNG, "selfie-1")
    assert falso.objetos[("bikoai-privado", nome)] == (PNG, "image/png")
    url = storage.url_assinada(nome, minutos=5)
    assert url.endswith("X-Amz-Expires=300") and nome in url  # link temporário, nunca público
    assert storage.ler(nome) == PNG


def test_rotinas_por_http_protegidas_por_segredo(client, monkeypatch):
    monkeypatch.setattr(settings, "CRON_SECRET", "")
    assert client.get("/cron/worker").status_code == 503  # desligado sem segredo
    monkeypatch.setattr(settings, "CRON_SECRET", "segredo-cron")
    assert client.get("/cron/worker").status_code == 401
    assert client.get("/cron/worker", headers={"Authorization": "Bearer errado"}).status_code == 401
    r = client.get("/cron/worker", headers={"Authorization": "Bearer segredo-cron"})
    assert r.status_code == 200 and "sem_pix" in r.json()["resumo"]


def test_ia_aprende_pelo_banco(client, admin_headers):
    from app.services import ai
    from tests.test_fluxo import _colaborador_pronto

    hc = _colaborador_pronto(client, "aprende@teste.dev")
    client.post("/assistente", headers=hc, json={"texto": "posso levar marmita pro bico?"})
    p = next(x for x in client.get("/admin/perguntas", headers=admin_headers).json() if x["texto"] == "posso levar marmita pro bico?")
    client.post(f"/admin/perguntas/{p['id']}/responder", headers=admin_headers, json={"resposta": "Pode sim; combine o horário de almoço com o responsável."})
    assert "posso levar marmita pro bico?" in ai.base_conhecimento() and "horário de almoço" in ai.base_conhecimento()


def test_sentry_inicializa_sem_dados_pessoais():
    import sentry_sdk

    sentry_sdk.init(dsn="https://chave@glitchtip.exemplo/1", environment="teste", traces_sample_rate=0.1,
                    data_collection={"user_info": False, "http_bodies": []})
    assert sentry_sdk.get_client().is_active()
    sentry_sdk.init(dsn=None)  # desliga de novo para não afetar os outros testes
