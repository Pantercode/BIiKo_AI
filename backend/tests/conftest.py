import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="bikoai-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = os.path.join(_tmp, "uploads")
os.environ["LOGIN_2FA"] = "false"
os.environ["LLM_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""  # os testes nunca usam (nem gastam) a chave real
os.environ["MODO_DEV"] = "true"
os.environ["WEBHOOK_SECRET"] = "segredo-teste"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.security import criar_token, hash_senha  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_headers(client):
    with SessionLocal() as db:
        u = Usuario(tipo="admin", nome="Admin Teste", email="admin@teste.dev", senha_hash=hash_senha("admin12345"), status="ativo")
        db.add(u)
        db.commit()
        return {"Authorization": f"Bearer {criar_token(u)}"}
