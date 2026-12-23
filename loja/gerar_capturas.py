#!/usr/bin/env python3
"""Gera as capturas de celular para o Google Play (1080x1920 cada) em loja/capturas/.

Abre o app em Chromium (viewport 360x640, escala 3), injeta uma conta de exemplo e
fotografa 5 telas: início, itens, pessoas, resultado e revisão do recibo.
Uso: python3 loja/gerar_capturas.py
"""
import functools
import http.server
import json
import mimetypes
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "loja" / "capturas"
SAIDA.mkdir(parents=True, exist_ok=True)
PORTA = 8766
CHROME = "/home/administrator/.hermes/tools/chromium-1254/chrome-linux64/chrome"
mimetypes.add_type("application/manifest+json", ".webmanifest")

CONTA = {
    "id": "demo1", "titulo": "Bar do Zé", "local": "Sexta, 20h", "criada": 1798000000000,
    "gorjeta": 10, "taxa": 8, "desconto": 0, "pagador": None, "igual": False, "foto": None,
    "pessoas": [{"id": "p1", "nome": "Ana"}, {"id": "p2", "nome": "Bruno"},
                {"id": "p3", "nome": "Carla"}, {"id": "p4", "nome": "Davi"}],
    "itens": [
        {"id": "i1", "nome": "Caipirinha", "preco": 1245, "qty": 2, "quem": ["p1"]},
        {"id": "i2", "nome": "Porção de fritas", "preco": 3250, "qty": 1, "quem": ["p1", "p2"]},
        {"id": "i3", "nome": "Chopp claro", "preco": 1100, "qty": 3, "quem": None},
        {"id": "i4", "nome": "Bolinho de bacalhau", "preco": 1800, "qty": 1, "quem": ["p2"]},
        {"id": "i5", "nome": "Água mineral", "preco": 250, "qty": 2, "quem": None},
    ],
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), functools.partial(Handler, directory=str(RAIZ)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        ctx = b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=3, is_mobile=True,
                            has_touch=True, locale="pt-BR")
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORTA}/index.html", wait_until="load")
        conta = dict(CONTA)
        conta["pagador"] = "p1"
        pg.evaluate("(c) => { localStorage.setItem('splitit.v1', JSON.stringify({contas:[c], atual:c.id})); }", conta)
        pg.reload(wait_until="load")
        pg.wait_for_timeout(600)

        # 1 — início
        pg.click('[data-act="irContas"]') if pg.locator('[data-act="irContas"]').count() else None
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / "01-inicio.png"))

        # 2 — itens
        pg.click('[data-act="abrirConta"]')
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SAIDA / "02-itens.png"))
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / "03-fechamento.png"))

        # 4 — pessoas
        pg.click('[data-act="passo"][data-v="pessoas"]')
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SAIDA / "04-pessoas.png"))

        # 5 — resultado
        pg.click('[data-act="passo"][data-v="resultado"]')
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SAIDA / "05-resultado.png"))
        pg.evaluate("window.scrollTo(0, 520)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / "06-acerto.png"))

        # 7 — revisão do recibo (estado injetado, mesmo visual do OCR real)
        pg.click('[data-act="irContas"]')
        pg.wait_for_timeout(200)
        pg.click('[data-act="novaConta"]')
        pg.wait_for_timeout(300)
        pg.evaluate("""() => {
          const S = window.__splitit;
          S.UI().ocr = { estado: 'revisar', aviso: '', itens: [
            { id:'a', nome:'Caipirinha', preco:1245, qty:2, sel:true },
            { id:'b', nome:'Porção de fritas', preco:3250, qty:1, sel:true },
            { id:'c', nome:'Chopp claro', preco:1100, qty:3, sel:true },
            { id:'d', nome:'Bolinho de bacalhau', preco:1800, qty:1, sel:true },
            { id:'e', nome:'Água mineral', preco:250, qty:2, sel:true } ] };
          S.render();
        }""")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SAIDA / "07-recibo-lido.png"))
        b.close()
    print("capturas em", SAIDA)
    for f in sorted(SAIDA.glob("*.png")):
        print(" ", f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
