#!/usr/bin/env python3
"""Gera os icones do Splitit (PWA + Play) em icons/.

Uso: python tools/gerar_icones.py
Recibo estilizado cortado por uma linha pontilhada (o gesto de dividir a conta).
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
PADRAO = RAIZ / "icons"
PADRAO.mkdir(exist_ok=True)

BG = (11, 15, 20)
LIME = (200, 247, 81)
BRANCO = (240, 244, 249)
TINTA = (38, 48, 63)


def desenha(tam, maskable=False):
    S = 4
    W = tam * S

    # fundo + luz (radial) em camada cheia
    img = Image.new("RGBA", (W, W), BG + (255,))
    g = ImageOps.invert(Image.radial_gradient("L")).resize((W, W), Image.LANCZOS)
    alfa = g.point(lambda v: int((v / 255) ** 2.1 * 110))
    brilho = Image.new("RGBA", (W, W), LIME + (0,))
    brilho.putalpha(alfa)
    img.alpha_composite(brilho, (-int(W * 0.18), -int(W * 0.30)))

    d = ImageDraw.Draw(img)

    k = 0.56 if maskable else 0.66
    pw = W * k * 0.68
    ph = W * k * 1.10
    cx, cy = W / 2, W / 2
    x0, y0 = cx - pw / 2, cy - ph / 2
    x1, y1 = cx + pw / 2, cy + ph / 2

    # sombra
    sombra = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0, y0 + W * 0.03, x1 + W * 0.02, y1 + W * 0.04],
                                             radius=W * 0.04, fill=(0, 0, 0, 140))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(W * 0.03)))
    d = ImageDraw.Draw(img)

    # papel com picote embaixo
    dentes = 6
    passo = pw / dentes
    pts = [(x0, y0), (x1, y0), (x1, y1 - passo * 0.5)]
    for i in range(dentes - 1, -1, -1):
        bx = x0 + passo * i
        pts.append((bx + passo / 2, y1))
        pts.append((bx, y1 - passo * 0.5))
    d.polygon(pts, fill=BRANCO)

    # cabecalho lime
    cab = ph * 0.21
    d.rounded_rectangle([x0, y0, x1, y0 + cab], radius=int(pw * 0.10), fill=LIME)
    d.rectangle([x0, y0 + cab * 0.55, x1, y0 + cab], fill=LIME)

    # linhas de itens
    pad = pw * 0.15
    lh = ph * 0.046
    for frac, larg in ((0.31, 0.62), (0.405, 0.44), (0.50, 0.55)):
        yy = y0 + ph * frac
        d.rounded_rectangle([x0 + pad, yy, x0 + pad + (pw - 2 * pad) * larg, yy + lh],
                            radius=int(lh * 0.5), fill=TINTA)

    # linha do total
    yt = y0 + ph * 0.60
    d.rounded_rectangle([x0 + pad, yt, x0 + pad + (pw - 2 * pad) * 0.42, yt + lh * 1.25],
                        radius=int(lh * 0.62), fill=LIME)
    d.rounded_rectangle([x1 - pad - (pw - 2 * pad) * 0.27, yt, x1 - pad, yt + lh * 1.25],
                        radius=int(lh * 0.62), fill=TINTA)

    # linha de corte pontilhada
    ax, ay = W * 0.06, W * 0.47
    bx, by = W * 0.94, W * 0.80
    n = 9
    for i in range(0, n, 2):
        t0, t1 = i / n, (i + 1.05) / n
        p = (ax + (bx - ax) * t0, ay + (by - ay) * t0)
        q = (ax + (bx - ax) * t1, ay + (by - ay) * t1)
        d.line([p, q], fill=BG, width=int(W * 0.050))
        d.line([p, q], fill=LIME, width=int(W * 0.026))

    if not maskable:
        mascara = Image.new("L", (W, W), 0)
        ImageDraw.Draw(mascara).rounded_rectangle([0, 0, W - 1, W - 1], radius=int(W * 0.225), fill=255)
        fora = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        fora.paste(img, (0, 0), mascara)
        img = fora

    return img.resize((tam, tam), Image.LANCZOS)


for tam in (192, 512, 1024):
    desenha(tam).save(PADRAO / f"icon-{tam}.png")
desenha(512, maskable=True).save(PADRAO / "maskable-512.png")
desenha(180).save(PADRAO / "apple-touch-icon.png")
desenha(1024).convert("RGB").save(PADRAO / "play-512.png")
print("icones gerados em", PADRAO)
