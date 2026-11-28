"""Gera todos os PNGs do app a partir dos vetores da marca (docs/marca/*.svg).

Uso (na raiz do projeto):  python docs/marca/gerar_icones.py
Precisa do Playwright (pip install playwright && playwright install chromium).
"""
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

MARCA = Path(__file__).resolve().parent
RAIZ = MARCA.parent.parent
ASSETS = RAIZ / "mobile" / "assets"
PORTAL = RAIZ / "empresa-web" / "public"

noite = (MARCA / "icone-noite.svg").read_text(encoding="utf-8")
claro = (MARCA / "icone-claro.svg").read_text(encoding="utf-8")


def sem_fundo(svg: str, escala: float = 0.68) -> str:
    """Só o K (Android adaptativo): tira o quadrado e encolhe para a área segura."""
    svg = re.sub(r"<rect[^>]*/>", "", svg)
    d = (1 - escala) * 512
    return svg.replace('<g filter="url(#sombra)"', f'<g transform="translate({d} {d}) scale({escala})"><g filter="url(#sombra)"').replace("</svg>", "</g></svg>")


def monocromatico(svg: str) -> str:
    s = sem_fundo(svg)
    s = re.sub(r'stroke="url\(#[a-z]+\)"', 'stroke="#FFFFFF"', s)
    s = s.replace('stroke="#FF7A1A"', 'stroke="none"').replace('filter="url(#sombra)"', "")
    return s


def fundo_quadrado(svg: str) -> str:
    """Fundo do ícone adaptativo: só o degradê, quadrado (o Android recorta)."""
    s = re.sub(r"<g filter=.*?</g>", "", svg, flags=re.S)
    return s.replace('rx="232"', 'rx="0"')


SAIDAS = [
    (noite, ASSETS / "icon.png", 1024),
    (sem_fundo(noite), ASSETS / "android-icon-foreground.png", 1024),
    (fundo_quadrado(noite), ASSETS / "android-icon-background.png", 1024),
    (monocromatico(noite), ASSETS / "android-icon-monochrome.png", 1024),
    (noite, ASSETS / "splash-icon.png", 512),
    (noite, ASSETS / "favicon.png", 48),
    (noite, MARCA / "icone-noite-512.png", 512),
    (claro, MARCA / "icone-claro-512.png", 512),
]

with sync_playwright() as p:
    nav = p.chromium.launch()
    for svg, destino, tam in SAIDAS:
        pg = nav.new_page(viewport={"width": tam, "height": tam})
        pg.set_content(f'<html><body style="margin:0;background:transparent">{svg.replace("<svg ", f"<svg width=\"{tam}\" height=\"{tam}\" ", 1)}</body></html>')
        pg.screenshot(path=str(destino), omit_background=True, clip={"x": 0, "y": 0, "width": tam, "height": tam})
        pg.close()
        print("ok", destino.relative_to(RAIZ))
    nav.close()

(PORTAL / "icone.svg").write_text(noite, encoding="utf-8")
(MARCA / "noite.svg").write_text(noite, encoding="utf-8")
print("ok empresa-web/public/icone.svg e docs/marca/noite.svg")
