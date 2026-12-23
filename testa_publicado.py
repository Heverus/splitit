#!/usr/bin/env python3
"""Confere o Splitit publicado em https://heverus.github.io/splitit/ (versão no ar, não a local).

Testa: HTTPS, manifest, service worker, instalação (critérios PWA), fluxo até o resultado,
OCR real com o recibo sintético e o assetlinks.json da raiz.
Uso: python3 testa_publicado.py
"""
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "https://heverus.github.io/splitit/"
RAIZ = Path(__file__).resolve().parent
CHROME = "/home/administrator/.hermes/tools/chromium-1254/chrome-linux64/chrome"
FALHAS, ERROS = [], []


def confere(nome, ok, det=""):
    print(("  OK   " if ok else "  FALHA") + " " + nome + ((" — " + str(det)) if det else ""))
    if not ok:
        FALHAS.append(nome)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, locale="pt-BR")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: ERROS.append("pageerror: " + str(e)))
    pg.on("console", lambda m: ERROS.append("console: " + m.text) if m.type == "error" else None)
    r = pg.goto(URL, wait_until="load")
    print("1. No ar")
    confere("HTTP 200", r.status == 200, r.status)
    confere("título", "Splitit" in pg.title())
    pg.wait_for_timeout(1200)
    confere("sem rolagem horizontal", pg.evaluate("document.documentElement.scrollWidth - innerWidth") == 0)

    print("2. PWA instalável")
    man = pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
    confere("manifest: nome/display/ícones", man["name"].startswith("Splitit") and man["display"] == "standalone"
            and len(man["icons"]) == 3, man["short_name"])
    sw = pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)")
    confere("service worker ativo", sw is True)
    cdp = ctx.new_cdp_session(pg)
    inst = cdp.send("Page.getInstallabilityErrors")
    # 'in-incognito' é só o contexto limpo do teste; qualquer outro erro seria real
    erros_inst = [e for e in inst.get("installabilityErrors", []) if e.get("errorId") != "in-incognito"]
    confere("Chrome considera instalável (sem erros reais)", erros_inst == [], erros_inst)
    confere("assetlinks na raiz", pg.evaluate("fetch('https://heverus.github.io/.well-known/assetlinks.json').then(r => r.status)") == 200)
    confere("assetlinks com o package", pg.evaluate("fetch('https://heverus.github.io/.well-known/assetlinks.json').then(r => r.text()).then(t => t.includes('br.com.heverus.splitit'))"))

    print("3. Fluxo publicado + OCR")
    pg.click('[data-act="novaConta"]')
    pg.wait_for_selector('[data-act="tirarFoto"]')
    pg.set_input_files("#arquivo", str(RAIZ / "tools" / "recibo_teste.png"))
    t0 = time.time()
    pg.wait_for_function("window.__splitit.UI().ocr && ['revisar','colar'].includes(window.__splitit.UI().ocr.estado)", timeout=240000)
    o = pg.evaluate("window.__splitit.UI().ocr")
    confere("OCR no ar leu o recibo", o.get("estado") == "revisar", f"{round(time.time()-t0,1)}s {o.get('estado')}")
    if o.get("estado") == "revisar":
        confere("5 itens lidos", len(o["itens"]) == 5, [i["nome"] for i in o["itens"]])
        pg.click('[data-act="aplicarOcr"]')
        pg.wait_for_timeout(300)
        pg.click('[data-act="passo"][data-v="pessoas"]')
        for nome in ("Ana", "Bruno", "Carla", "Davi"):
            pg.fill("#novaPessoa", nome)
            pg.press("#novaPessoa", "Enter")
            pg.wait_for_timeout(100)
        pg.click('[data-act="passo"][data-v="resultado"]')
        pg.wait_for_selector('[data-act="pagador"]')
        res = pg.evaluate("(() => { const c = window.__splitit.DB().contas[0]; const r = window.__splitit.calcular(c); return { total: r.total, soma: r.pessoas.reduce((s,p)=>s+p.total,0), txt: window.__splitit.textoDivisao(c,r) }; })()")
        confere("soma das partes == total", res["soma"] == res["total"] == 12474, res["total"])
        confere("texto pronto para compartilhar", "Ana:" in res["txt"] and "Total" in res["txt"])
        pg.screenshot(path=str(RAIZ / "shots" / "publicado-resultado.png"), full_page=True)

    confere("zero erros de JS", not ERROS, ERROS[:4])
    b.close()

print("\n" + ("PUBLICADO OK" if not FALHAS else f"FALHAS: {FALHAS}"))
sys.exit(1 if FALHAS else 0)
