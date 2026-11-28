"""Tira prints reais dos apps funcionando e monta as galerias do README.

Pré-requisitos: a demonstração rodando (.\\iniciar-demo.ps1) com os dados de exemplo, e o Playwright
(pip install playwright && playwright install chromium).
Uso, na raiz do projeto:  python docs/telas/gerar_prints.py

Gera em docs/telas/:
  desktop/, iphone/, android/   prints de cada tela
  galeria-desktop.png, galeria-iphone.png, galeria-android.png   galerias com moldura, usadas no README

Observação: o app do colaborador é o mesmo código para Android e iPhone. Aqui ele roda na versão
navegador (Expo web) no tamanho exato da tela de cada aparelho. No celular de verdade, a barra de
status, a digital/rosto e os alertas do sistema são os nativos de cada plataforma.
"""
import base64
import json
import re
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

PASTA = Path(__file__).resolve().parent
API, PORTAL, APP = "http://localhost:8000", "http://localhost:5173", "http://localhost:8081"

APARELHOS = {
    "iphone": {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True,
               "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"},
    "android": {"viewport": {"width": 412, "height": 915}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True,
                "user_agent": "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"},
}

# (arquivo, rota, texto que confirma que a tela carregou, legenda)
TELAS_APP = [
    ("01-entrar", "/login", "Criar conta grátis", "Entrar: e-mail e senha uma vez; depois, digital ou rosto"),
    ("02-conversa", "/", "Posso te mostrar bicos", "Início: conversa com o assistente (bicos, pagamentos, ajuda)"),
    ("03-bicos", "/bicos", "perto de você", "Bicos perto de casa, com selos Urgente, Negociável e Preço fixo"),
    ("04-detalhe", "/vaga/{cozinheiro}", "Sua diária", "Detalhe do bico: local, data, diária e quanto você recebe"),
    ("05-negociacoes", "/negociacoes", "Acompanhe suas propostas", "Negociações: histórico de valores, aceitar ou contrapropor"),
    ("06-meus-bicos", "/meus-bicos", "Do Pix da empresa", "Meus bicos: a receber, linha do tempo e data do Pix"),
    ("07-identidade", "/identidade", "Novo código em", "Identidade digital: foto verificada e QR que muda a cada 5 min"),
    ("08-seguranca", "/seguranca", "Antes do 1º bico", "Antes do 1º bico: termo, treinamentos, kit e chave Pix"),
    ("09-perfil", "/perfil", "Identidade digital", "Perfil: raio, turnos, dias, profissões, Pix e excluir conta"),
    ("10-ajuda", "/ajuda", "Ligue 192", "Preciso de ajuda: 192 e registro que aciona o seguro"),
]

TELAS_PORTAL = [
    ("01-painel", "/", "Vagas abertas", "Painel: prazo do Pix em destaque, vagas abertas e quem está trabalhando"),
    ("02-candidatos", "/vagas/{cozinheiro}", "Candidatos", "Vaga e candidatos: valor pedido, diferença e justificativa; contratar ou contrapropor"),
    ("03-publicar", "/publicar", "Perfil do profissional", "Publicar vaga em 3 passos: profissão da CBO, perfil e atividades"),
    ("04-pagamentos", "/contratos", "Como você quer pagar?", "Contratos e pagamentos: 5 formas, adicionais por dia, bônus e liberar pagamento"),
    ("05-relatorio", "/relatorio", "Total contratado no mês", "Relatório mensal com totais e planilha"),
    ("06-consultor", "/", "Vagas abertas", "Consultor IA: responde com os dados da empresa"),
]


def token(email: str) -> str:
    req = urllib.request.Request(f"{API}/auth/login", data=json.dumps({"email": email, "senha": "bikoai123", "device_id": "web"}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["token"]


def id_vaga(titulo: str) -> int:
    req = urllib.request.Request(f"{API}/vagas/minhas", headers={"Authorization": f"Bearer {token('empresa@bikoai.dev')}"})
    return next(v["id"] for v in json.load(urllib.request.urlopen(req)) if v["titulo"] == titulo)


def codigo_2fa(pg: Page, campo, botao) -> None:
    pg.wait_for_timeout(1500)
    m = re.search(r"teste: (\d{6})", pg.inner_text("body"))
    if m:
        campo().fill(m.group(1))
        botao().click()


def b64(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def galeria(nav, itens: list[tuple[Path, str]], tipo: str, titulo: str, destino: Path) -> None:
    """Monta uma imagem com as telas em moldura (computador, iPhone ou Android) e legendas."""
    if tipo == "desktop":
        moldura = lambda src: (  # noqa: E731
            '<div class="pc"><div class="barra"><i></i><i></i><i></i><span>bikoai.com.br</span></div>'
            f'<img src="{src}"></div>'
        )
        colunas, largura = 2, 1500
    else:
        camera = '<div class="ilha"></div>' if tipo == "iphone" else '<div class="furo"></div>'
        status = f'<div class="status {tipo}"><b>9:41</b>{camera}<span>▂▄▆ ◔ ▮▮▮</span></div>'
        moldura = lambda src: f'<div class="cel {tipo}"><div class="tela">{status}<img src="{src}"></div></div>'  # noqa: E731
        colunas, largura = 5, 1700
    cards = "".join(f'<figure>{moldura(b64(p))}<figcaption>{leg}</figcaption></figure>' for p, leg in itens)
    html = f"""<html><head><style>
      body {{ margin:0; font-family: Sora, Segoe UI, sans-serif; background: linear-gradient(160deg,#eef3ff,#e9fbf3); }}
      h1 {{ font-size: 30px; color:#1B2559; margin: 28px 36px 6px; }}
      p.sub {{ margin: 0 36px 18px; color:#5E6A8F; font-size: 16px; }}
      .grade {{ display:grid; grid-template-columns: repeat({colunas}, 1fr); gap: 26px; padding: 8px 36px 36px; }}
      figure {{ margin:0; display:flex; flex-direction:column; align-items:center; gap:12px; }}
      figcaption {{ font-size: 14px; color:#1B2559; text-align:center; max-width: 300px; line-height:1.35; }}
      .cel {{ position:relative; background:#111827; border-radius:46px; padding:12px; box-shadow:0 18px 40px rgba(27,37,89,.25); }}
      .cel.android {{ border-radius:34px; padding:10px; background:#1f2937; }}
      .tela {{ width: 260px; border-radius:36px; overflow:hidden; background:#F5F8FF; }}
      .cel.android .tela {{ border-radius:26px; }}
      .cel img {{ width: 260px; display:block; }}
      /* barra de status do sistema: o app fica abaixo dela, como no aparelho */
      .status {{ position:relative; height:34px; display:flex; align-items:center; justify-content:space-between; padding:0 22px; font-size:11px; color:#1B2559; background:#F5F8FF; }}
      .status.android {{ height:26px; padding:0 16px; font-size:10px; }}
      .status span {{ font-size:8px; letter-spacing:1px; }}
      .ilha {{ position:absolute; top:7px; left:50%; transform:translateX(-50%); width:78px; height:22px; background:#111827; border-radius:14px; }}
      .furo {{ position:absolute; top:7px; left:50%; transform:translateX(-50%); width:12px; height:12px; background:#111827; border-radius:50%; }}
      .pc {{ background:#fff; border-radius:14px; overflow:hidden; box-shadow:0 18px 40px rgba(27,37,89,.2); border:1px solid #dfe6f5; }}
      .pc img {{ width: 690px; display:block; }}
      .barra {{ display:flex; align-items:center; gap:7px; padding:10px 14px; background:#f1f4fb; border-bottom:1px solid #e1e7f5; }}
      .barra i {{ width:11px; height:11px; border-radius:50%; background:#ff5f57; }} .barra i:nth-child(2) {{ background:#febc2e; }} .barra i:nth-child(3) {{ background:#28c840; }}
      .barra span {{ margin-left:14px; background:#fff; border-radius:8px; padding:3px 12px; font-size:12px; color:#5E6A8F; }}
    </style></head><body><h1>{titulo}</h1>
    <p class="sub">Prints reais dos apps funcionando com os dados de demonstração.</p><div class="grade">{cards}</div></body></html>"""
    pg = nav.new_page(viewport={"width": largura, "height": 800})
    pg.set_content(html)
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(destino), full_page=True)
    pg.close()


def main() -> None:
    cozinheiro = id_vaga("Cozinheiro para evento")
    with sync_playwright() as p:
        nav = p.chromium.launch()

        # App do colaborador: iPhone e Android
        for aparelho, cfg in APARELHOS.items():
            pasta = PASTA / aparelho
            pasta.mkdir(exist_ok=True)
            ctx = nav.new_context(**cfg)
            pg = ctx.new_page()
            pg.goto(APP)
            pg.wait_for_selector("text=Criar conta grátis", timeout=60000)
            pg.screenshot(path=str(pasta / "01-entrar.png"))
            pg.get_by_label("E-mail").fill("ana@bikoai.dev")
            pg.get_by_label("Senha").fill("bikoai123")
            pg.get_by_role("button", name="Entrar").click()
            codigo_2fa(pg, lambda: pg.get_by_label("Código de 6 dígitos"), lambda: pg.get_by_role("button", name="Confirmar código"))
            pg.wait_for_selector("text=Posso te mostrar bicos", timeout=30000)
            itens = [(pasta / "01-entrar.png", TELAS_APP[0][3])]
            for nome, rota, espera, legenda in TELAS_APP[1:]:
                pg.goto(APP + rota.format(cozinheiro=cozinheiro))
                pg.wait_for_selector(f"text={espera}", timeout=30000)
                if nome == "02-conversa":
                    pg.get_by_role("button", name="Quando eu recebo?").click()
                    pg.wait_for_selector("text=Seus recebimentos", timeout=15000)
                pg.wait_for_timeout(1000)
                pg.screenshot(path=str(pasta / f"{nome}.png"))
                itens.append((pasta / f"{nome}.png", legenda))
            ctx.close()
            nome_aparelho = "iPhone" if aparelho == "iphone" else "Android"
            galeria(nav, itens, aparelho, f"App do colaborador no {nome_aparelho}", PASTA / f"galeria-{aparelho}.png")
            print("ok", aparelho)

        # Portal das empresas: computador
        pasta = PASTA / "desktop"
        pasta.mkdir(exist_ok=True)
        ctx = nav.new_context(viewport={"width": 1366, "height": 860}, device_scale_factor=1.5)
        pg = ctx.new_page()
        pg.goto(PORTAL)
        pg.fill("#email", "empresa@bikoai.dev")
        pg.fill("#senha", "bikoai123")
        pg.click("button:has-text('Entrar')")
        codigo_2fa(pg, lambda: pg.locator("#codigo"), lambda: pg.locator("button:has-text('Confirmar código')"))
        pg.wait_for_selector("text=Vagas abertas", timeout=30000)
        itens = []
        for nome, rota, espera, legenda in TELAS_PORTAL:
            pg.goto(PORTAL + rota.format(cozinheiro=cozinheiro))
            pg.wait_for_selector(f"text={espera}", timeout=30000)
            if nome == "06-consultor":
                pg.click("text=Consultor IA")
                pg.locator(".assistente .chip", has_text="Candidatos esperando").click()
                pg.wait_for_selector(".assistente .msg.bot >> nth=1", timeout=15000)
            pg.wait_for_timeout(900)
            pg.screenshot(path=str(pasta / f"{nome}.png"))
            itens.append((pasta / f"{nome}.png", legenda))
        ctx.close()
        galeria(nav, itens, "desktop", "Portal das empresas no computador", PASTA / "galeria-desktop.png")
        print("ok desktop")
        nav.close()


if __name__ == "__main__":
    main()
