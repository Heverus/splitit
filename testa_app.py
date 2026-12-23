#!/usr/bin/env python3
"""Verificação do Splitit em Chromium real (viewport de celular 390x844).

Sobe um servidor local, roda os fluxos de verdade (colar recibo → pessoas → resultado),
confere a matemática contra uma implementação independente em Python, testa PWA
e o OCR com um recibo sintético. Salva capturas em shots/.

Uso: python3 testa_app.py [--sem-ocr]
"""
import functools
import http.server
import json
import mimetypes
import sys
import threading
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent
PORTA = 8765
CHROME = "/home/administrator/.hermes/tools/chromium-1254/chrome-linux64/chrome"
SHOTS = RAIZ / "shots"
SHOTS.mkdir(exist_ok=True)
ERROS = []
FALHAS = []

mimetypes.add_type("application/manifest+json", ".webmanifest")


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def servidor():
    f = functools.partial(Handler, directory=str(RAIZ))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), f)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def confere(nome, ok, detalhe=""):
    print(("  OK   " if ok else "  FALHA") + " " + nome + ((" — " + str(detalhe)) if detalhe else ""))
    if not ok:
        FALHAS.append(nome)


# ── implementação independente de referência (centavos) ──
def ref_calcular(conta):
    ids = [p["id"] for p in conta["pessoas"]]
    n = len(ids)
    base = {i: 0 for i in ids}
    subtotal = 0
    for it in conta["itens"]:
        subtotal += it["preco"] * it["qty"]
    if conta.get("igual") and n:
        div, resto = divmod(subtotal, n)
        for k, i in enumerate(ids):
            base[i] = div + (1 if k < resto else 0)
    else:
        for it in conta["itens"]:
            total = it["preco"] * it["qty"]
            alvo = [x for x in (it["quem"] or []) if x in ids] or ids[:]
            if not alvo:
                continue
            div, resto = divmod(total, len(alvo))
            for k, i in enumerate(alvo):
                base[i] += div + (1 if k < resto else 0)
    gorjeta = round(subtotal * (conta.get("gorjeta") or 0) / 100)
    taxa = round((conta.get("taxa") or 0) * 100)
    desc = round((conta.get("desconto") or 0) * 100)
    extras = gorjeta + taxa - desc
    parte = {i: 0 for i in ids}
    if n and extras:
        if subtotal > 0:
            fr = [{"id": i, "v": extras * base[i] / subtotal} for i in ids]
            import math
            sobra = extras
            for f in fr:
                f["q"] = math.floor(f["v"])
                sobra -= f["q"]
            fr.sort(key=lambda f: (-(f["v"] - f["q"]), -base[f["id"]]))
            k = 0
            while sobra != 0 and k < 1000:
                s = 1 if sobra > 0 else -1
                fr[k % len(fr)]["q"] += s
                sobra -= s
                k += 1
            for f in fr:
                parte[f["id"]] = f["q"]
        else:
            div = int(extras / n)
            resto = extras - div * n
            for k, i in enumerate(ids):
                parte[i] = div + (1 if k < abs(resto) else 0) * (1 if resto > 0 else -1)
    pessoas = [{"nome": p["nome"], "itens": base[p["id"]], "extras": parte[p["id"]], "total": base[p["id"]] + parte[p["id"]]} for p in conta["pessoas"]]
    return {"subtotal": subtotal, "extras": extras, "total": subtotal + extras, "pessoas": pessoas}


def main():
    com_ocr = "--sem-ocr" not in sys.argv
    servidor()
    base = f"http://127.0.0.1:{PORTA}/index.html"
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="pt-BR",
                            permissions=["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: ERROS.append("pageerror: " + str(e)))
        pg.on("console", lambda m: ERROS.append("console: " + m.text) if m.type == "error" else None)
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(600)

        print("1. Tela inicial")
        confere("título", "Splitit" in pg.title())
        confere("marca no topo", pg.locator(".marca").count() == 1)
        confere("CTA escanear", pg.locator('[data-act="novaContaFoto"]').is_visible())
        confere("sem rolagem horizontal", pg.evaluate("document.documentElement.scrollWidth - innerWidth") == 0)
        pg.screenshot(path=str(SHOTS / "01-home.png"))

        print("2. Parser do recibo (unidades)")
        casos = pg.evaluate("""() => {
          const P = window.__splitit.parseRecibo;
          return {
            a: P('BAR DO ZE\\n2x Caipirinha 24,90\\n1x Porcao de fritas 32,50\\nSubtotal 57,40\\nGorjeta 10% 5,74\\nTOTAL 63,14\\nObrigado'),
            b: P('CHOOP 12,00\\n10% Servico 1,20\\nCPF 123.456.789-00\\nTOTAL 13,20'),
            c: P(''),
            d: P('Agua 2 x 5,00\\nPorcao 32,50'),
            e: P('3x Chopp 33,00'),
            f: P('CERVEJA 9,90\\nBALAO 7,50'),
            j: P('2 Chopp 11,00 22,00\\n1 Batata 15,00'),
            g: window.__splitit.parseDinheiro('R$ 1.234,56'),
            h: window.__splitit.parseDinheiro('12,5'),
            i: window.__splitit.parseDinheiro('1500'),
          };
        }""")
        a = casos["a"]
        confere("2 itens na nota", len(a) == 2, [x["nome"] for x in a])
        confere("qtd 2 e preço unitário 1245", a[0]["qty"] == 2 and a[0]["preco"] == 1245, a[0])
        confere("fritas 3250", a[1]["preco"] == 3250 and a[1]["qty"] == 1, a[1])
        confere("ignora subtotal/gorjeta/total", all("total" not in x["nome"].lower() and "gorjeta" not in x["nome"].lower() for x in a))
        bb = casos["b"]
        confere("ignora CPF e serviço, pega chopp", len(bb) == 1 and bb[0]["nome"] == "CHOOP" and bb[0]["preco"] == 1200, bb)
        confere("texto vazio → nada", casos["c"] == [])
        confere("'2 x 5,00' vira qty 2 / 500", casos["d"][0]["qty"] == 2 and casos["d"][0]["preco"] == 500, casos["d"][0])
        confere("'3x Chopp 33,00' → 1100 x3", casos["e"][0]["preco"] == 1100 and casos["e"][0]["qty"] == 3, casos["e"][0])
        confere("2 linhas simples", len(casos["f"]) == 2 and casos["f"][1]["preco"] == 750, casos["f"])
        confere("linha com preço unitário e total (2 Chopp 11,00 22,00)",
                casos["j"][0]["qty"] == 2 and casos["j"][0]["preco"] == 1100 and casos["j"][1]["preco"] == 1500, casos["j"])
        confere("parseDinheiro", casos["g"] == 123456 and casos["h"] == 1250 and casos["i"] == 150000, casos)

        print("3. Fluxo real: colar recibo, 4 pessoas, atribuir item, fechar a conta")
        pg.click('button.btn-s[data-act="novaConta"]')
        pg.wait_for_selector('[data-act="abrirColar"]')
        pg.click('[data-act="abrirColar"]')
        pg.fill("#textoRecibo", "2x Caipirinha 12,45 24,90\n1x Porcao de fritas 32,50\n3x Chopp claro 11,00 33,00\n1x Bolinho de bacalhau 18,00\n2x Agua mineral 2,50 5,00\nTOTAL 113,40")
        pg.click('[data-act="lerTexto"]')
        pg.wait_for_selector('[data-act="aplicarOcr"]')
        pg.screenshot(path=str(SHOTS / "02-revisar.png"))
        n_revisar = pg.locator('[data-act="marcarOcr"]').count()
        confere("revisão traz 5 itens", n_revisar == 5, n_revisar)
        pg.click('[data-act="aplicarOcr"]')
        pg.wait_for_timeout(300)
        confere("5 itens na conta", pg.locator(".item").count() == 5, pg.locator(".item").count())
        confere("subtotal 113,40 no resumo", "113,40" in pg.inner_text("#rSub"), pg.inner_text("#rSub"))
        confere("total com gorjeta 10% = 124,74", "124,74" in pg.inner_text("#rTot"), pg.inner_text("#rTot"))
        pg.screenshot(path=str(SHOTS / "03-itens.png"), full_page=True)

        pg.click('[data-act="passo"][data-v="pessoas"]')
        for nome in ("Ana", "Bruno", "Carla", "Davi"):
            pg.fill("#novaPessoa", nome)
            pg.press("#novaPessoa", "Enter")
            pg.wait_for_timeout(120)
        st = pg.evaluate("window.__splitit.DB().contas[0]")
        confere("4 pessoas adicionadas", len(st["pessoas"]) == 4, [x["nome"] for x in st["pessoas"]])
        confere("campos de nome preservam o texto", pg.locator('[data-campo="pessoaNome"]').first.input_value() == "Ana")
        pg.screenshot(path=str(SHOTS / "04-pessoas.png"), full_page=True)

        # volta para itens: gorjeta 10% (já padrão) + taxa 8,00
        pg.click('[data-act="passo"][data-v="itens"]')
        pg.fill('input[data-campo="taxa"]', "8,00")
        pg.press('input[data-campo="taxa"]', "Tab")
        pg.wait_for_timeout(200)
        confere("taxa 8,00 aplicada", pg.evaluate("window.__splitit.DB().contas[0].taxa") == 8)

        # atribui Caipirinha só para Ana e Bolinho só para Bruno
        ids = pg.evaluate("(() => { const c = window.__splitit.DB().contas[0]; return {itens: c.itens.map(i => i.id), pessoas: c.pessoas.map(p => ({id:p.id, nome:p.nome}))}; })()")
        def atribuir(item_nome, manter):
            pg.evaluate("""(args) => {
              const c = window.__splitit.DB().contas[0];
              const it = c.itens.find(i => i.nome.includes(args.nome));
              it.quem = c.pessoas.filter(p => args.manter.includes(p.nome)).map(p => p.id);
              window.__splitit.render();
            }""", {"nome": item_nome, "manter": manter})
        atribuir("Caipirinha", ["Ana"])
        atribuir("Bolinho", ["Bruno"])
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "05-itens-atribuidos.png"), full_page=True)

        # também testa o sheet de "quem" de verdade no item Fritas: desmarca Carla e Davi
        pg.locator('.item:has(input[value*="fritas"]) [data-act="abrirQuem"]').first.click()
        pg.wait_for_selector('[data-act="quemSalvar"]')
        for nome in ("Carla", "Davi"):
            pid = next(x["id"] for x in ids["pessoas"] if x["nome"] == nome)
            pg.click(f'[data-act="marcarQuem"][data-id="{pid}"]')
        pg.screenshot(path=str(SHOTS / "06-sheet-quem.png"))
        pg.click('[data-act="quemSalvar"]')
        pg.wait_for_timeout(200)
        fritas = pg.evaluate("window.__splitit.DB().contas[0].itens.find(i => i.nome.includes('fritas'))")
        confere("sheet gravou 2 pessoas na fritas", len(fritas["quem"] or []) == 2, fritas)

        print("4. Matemática por consumo (contra referência independente)")
        conta = pg.evaluate("window.__splitit.DB().contas[0]")
        r = pg.evaluate("window.__splitit.calcular(window.__splitit.DB().contas[0])")
        ref = ref_calcular(conta)
        confere("subtotal igual", r["subtotal"] == ref["subtotal"], f'{r["subtotal"]} vs {ref["subtotal"]}')
        confere("soma das pessoas == total", sum(x["total"] for x in r["pessoas"]) == r["total"], (sum(x["total"] for x in r["pessoas"]), r["total"]))
        confere("cada pessoa bate com a referência",
                all(a["total"] == b["total"] and a["itens"] == b["itens"] and a["extras"] == b["extras"]
                    for a, b in zip(r["pessoas"], ref["pessoas"])),
                [(x["nome"], x["total"]) for x in r["pessoas"]])
        # checagem manual: Caipirinha 24,90 só Ana; Bolinho 18,00 só Bruno
        ana = next(x for x in r["pessoas"] if x["nome"] == "Ana")
        bruno = next(x for x in r["pessoas"] if x["nome"] == "Bruno")
        # fritas 32,50 entre Ana e Bruno → 16,25 cada; chopp 33,00 /4 = 8,25; agua 10,00/4 = 2,50
        esperado_ana = 2490 + 1625 + 825 + 125
        esperado_bruno = 1800 + 1625 + 825 + 125
        confere("Ana: itens 50,65", ana["itens"] == esperado_ana, (ana["itens"], esperado_ana))
        confere("Bruno: itens 43,75", bruno["itens"] == esperado_bruno, (bruno["itens"], esperado_bruno))

        print("5. Resultado, pagador e acerto")
        pg.click('[data-act="passo"][data-v="resultado"]')
        pg.wait_for_selector('[data-act="pagador"]')
        pg.screenshot(path=str(SHOTS / "07-resultado-sem-pagador.png"), full_page=True)
        ana_id = next(x["id"] for x in ids["pessoas"] if x["nome"] == "Ana")
        pg.click(f'[data-act="pagador"][data-v="{ana_id}"]')
        pg.wait_for_timeout(300)
        r2 = pg.evaluate("window.__splitit.calcular(window.__splitit.DB().contas[0])")
        confere("3 acertos para a Ana", len(r2["acertos"]) == 3, r2["acertos"])
        confere("soma dos acertos == total - parte da Ana",
                sum(x["valor"] for x in r2["acertos"]) == r2["total"] - next(x["total"] for x in r2["pessoas"] if x["nome"] == "Ana"))
        txt = pg.evaluate("(() => { const c = window.__splitit.DB().contas[0]; return window.__splitit.textoDivisao(c, window.__splitit.calcular(c)); })()")
        confere("texto tem nomes, total e acertos", all(k in txt for k in ["Ana:", "Bruno:", "Total", "→ Ana:"]), txt[-160:])
        pg.screenshot(path=str(SHOTS / "08-resultado-final.png"), full_page=True)
        confere("sem rolagem horizontal no resultado", pg.evaluate("document.documentElement.scrollWidth - innerWidth") == 0)

        print("6. Modo igual")
        pg.click('[data-act="modo"][data-v="igual"]')
        pg.wait_for_timeout(250)
        r3 = pg.evaluate("window.__splitit.calcular(window.__splitit.DB().contas[0])")
        totais = [x["total"] for x in r3["pessoas"]]
        confere("diferença máxima de 1 centavo", max(totais) - min(totais) <= 1, totais)
        confere("soma fecha o total", sum(totais) == r3["total"])
        pg.click('[data-act="modo"][data-v="consumo"]')
        pg.wait_for_timeout(200)

        print("7. Persistência e PWA")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(700)
        pg.click('[data-act="abrirConta"]')
        pg.wait_for_timeout(300)
        confere("conta sobreviveu ao reload", pg.evaluate("window.__splitit.DB().contas.length") == 1
                and pg.evaluate("window.__splitit.DB().contas[0].pessoas.length") == 4)
        pg.click('[data-act="passo"][data-v="resultado"]')
        pg.wait_for_timeout(200)
        confere("resultado igual depois do reload",
                "Ana" in pg.inner_text("main") and pg.evaluate("window.__splitit.calcular(window.__splitit.DB().contas[0]).total") == 11340 + 1134 + 800)

        man = pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
        confere("manifest: standalone e ícones 192/512/maskable",
                man["display"] == "standalone" and {i["sizes"] for i in man["icons"]} >= {"192x192", "512x512"}
                and any(i.get("purpose") == "maskable" for i in man["icons"]), man.get("name"))
        confere("manifest: tema e start_url", man["theme_color"] == "#0B0F14" and man["start_url"] == "./index.html")
        sw = pg.evaluate("navigator.serviceWorker.ready.then(r => ({ scope: r.scope, ativo: !!r.active }))")
        confere("service worker ativo", sw.get("ativo") is True, sw)
        pg.reload(wait_until="load")
        pg.wait_for_timeout(800)
        confere("SW controlando a página", pg.evaluate("!!navigator.serviceWorker.controller"))
        confere("cache do app povoado", pg.evaluate("caches.keys().then(k => k.length)") >= 1,
                pg.evaluate("caches.keys()"))
        # offline de verdade
        ctx.set_offline(True)
        pg.reload(wait_until="load")
        pg.wait_for_timeout(900)
        confere("abre offline (do cache)", pg.locator(".marca").count() == 1 and pg.evaluate("window.__splitit.DB().contas.length") == 1)
        pg.screenshot(path=str(SHOTS / "09-offline.png"))
        ctx.set_offline(False)
        pg.wait_for_timeout(400)

        print("8. Ajuda e privacidade")
        pg.click('[data-act="ir"][data-v="ajuda"]')
        pg.wait_for_timeout(200)
        confere("ajuda renderiza", "Três passos" in pg.inner_text("main"))
        confere("link da política no app", pg.locator('a[href="privacidade.html"]').count() >= 1)
        pg.screenshot(path=str(SHOTS / "10-ajuda.png"), full_page=True)
        pv = ctx.new_page()
        pv.goto(f"http://127.0.0.1:{PORTA}/privacidade.html", wait_until="load")
        confere("privacidade abre e tem contato", "Política de Privacidade" in pv.title() and "hcp001@gmail.com" in pv.inner_text("main"))
        pv.close()

        if com_ocr:
            print("9. OCR de verdade com recibo sintético (Tesseract.js do CDN)")
            pg.click('[data-act="ir"][data-v="contas"]')
            pg.wait_for_timeout(200)
            pg.click('[data-act="novaConta"]')
            pg.wait_for_selector('[data-act="tirarFoto"]')
            t0 = time.time()
            pg.set_input_files("#arquivo", str(RAIZ / "tools" / "recibo_teste.png"))
            try:
                pg.wait_for_function("window.__splitit.UI().ocr && ['revisar','colar'].includes(window.__splitit.UI().ocr.estado)", timeout=240000)
                dt = round(time.time() - t0, 1)
                o = pg.evaluate("window.__splitit.UI().ocr")
                confere("OCR terminou em < 240s", dt < 240, f"{dt}s estado={o.get('estado')}")
                if o.get("estado") == "revisar":
                    nomes = [i["nome"].lower() for i in o["itens"]]
                    confere("OCR achou >= 4 itens", len(o["itens"]) >= 4, o["itens"])
                    confere("OCR leu Caipirinha", any("caipirinha" in n for n in nomes), nomes)
                    pg.screenshot(path=str(SHOTS / "11-ocr-revisar.png"), full_page=True)
                else:
                    confere("OCR deveria ter lido o recibo", False, o)
            except Exception as e:
                confere("OCR rodou", False, str(e)[:200])
                pg.screenshot(path=str(SHOTS / "11-ocr-falha.png"))

        confere("zero erros de JS", not ERROS, ERROS[:5])
        b.close()

    print("\n" + ("TODOS OS TESTES PASSARAM" if not FALHAS else f"FALHAS: {FALHAS}"))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
