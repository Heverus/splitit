#!/usr/bin/env python3
"""Gera og-image.jpg (1200x630) e tools/recibo_teste.png (recibo sintético para testar o OCR).

Uso: python tools/gerar_midias.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
F = "/usr/share/fonts/truetype/dejavu/"
L = "/usr/share/fonts/truetype/lato/"

BG = (11, 15, 20)
CARD = (20, 26, 34)
LINHA = (37, 48, 64)
LIME = (200, 247, 81)
TXT = (238, 242, 247)
MUT = (140, 153, 171)


def fonte(nome, tam):
    for p in (F + nome, L + nome, "/usr/share/fonts/truetype/liberation/" + nome):
        try:
            return ImageFont.truetype(p, tam)
        except Exception:
            continue
    return ImageFont.load_default()


def og():
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), BG)
    # brilho (canvas grande, recortado pela área da imagem)
    g = Image.new("L", (1700, 1700), 0)
    dg = ImageDraw.Draw(g)
    dg.ellipse([100, 100, 1600, 1600], fill=120)
    g = g.filter(ImageFilter.GaussianBlur(180)).crop((400, 300, 400 + W, 300 + H))
    brilho = Image.new("RGB", (W, H), LIME)
    img.paste(brilho, (0, 0), g)
    # escurece o lado esquerdo para o texto
    esc = Image.new("RGB", (W, H), BG)
    mg = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mg).rectangle([0, 0, 640, H], fill=235)
    mg = mg.filter(ImageFilter.GaussianBlur(90))
    img.paste(esc, (0, 0), mg)

    d = ImageDraw.Draw(img)
    # marca
    d.rounded_rectangle([80, 80, 118, 118], radius=11, fill=LIME)
    d.text((99, 99), "÷", font=fonte("DejaVuSans-Bold.ttf", 26), fill=BG, anchor="mm")
    d.text((134, 99), "Splitit", font=fonte("DejaVuSans-Bold.ttf", 30), fill=TXT, anchor="lm")

    d.text((80, 170), "Racha a conta\ndo bar em 10s", font=fonte("DejaVuSans-Bold.ttf", 66), fill=TXT, spacing=8)
    d.text((80, 342), "Foto do recibo → itens lidos →\nconta por pessoa, com gorjeta e acerto.",
           font=fonte("DejaVuSans.ttf", 28), fill=MUT, spacing=10)

    x = 80
    for t in ["grátis", "funciona offline", "sem cadastro"]:
        larg = 46 + d.textlength(t, font=fonte("DejaVuSans-Bold.ttf", 20))
        d.rounded_rectangle([x, 486, x + larg, 534], radius=24, outline=LIME, width=2)
        d.text((x + larg / 2, 510), t, font=fonte("DejaVuSans-Bold.ttf", 20), fill=LIME, anchor="mm")
        x += larg + 14

    # mock do app
    px0, py0, px1, py1 = 700, 44, 1080, 626
    d.rounded_rectangle([px0, py0, px1, py1], radius=44, fill=(8, 11, 15), outline=LINHA, width=3)
    d.rounded_rectangle([px0 + 16, py0 + 16, px1 - 16, py1 - 16], radius=34, fill=CARD)
    d.text((px0 + 46, py0 + 52), "Conta do bar", font=fonte("DejaVuSans-Bold.ttf", 26), fill=TXT)
    d.text((px0 + 46, py0 + 86), "4 pessoas · por consumo", font=fonte("DejaVuSans.ttf", 17), fill=MUT)

    pessoas = [("Ana", "48,20", (200, 247, 81)), ("Bruno", "31,90", (255, 184, 77)),
               ("Carla", "26,40", (127, 209, 255)), ("Davi", "23,60", (255, 154, 193))]
    y = py0 + 130
    for nome, valor, cor in pessoas:
        d.rounded_rectangle([px0 + 30, y, px1 - 30, y + 74], radius=16, fill=(28, 36, 47), outline=LINHA, width=1)
        d.ellipse([px0 + 46, y + 21, px0 + 78, y + 53], fill=cor)
        d.text((px0 + 62, y + 37), nome[0], font=fonte("DejaVuSans-Bold.ttf", 16), fill=BG, anchor="mm")
        d.text((px0 + 92, y + 37), nome, font=fonte("DejaVuSans-Bold.ttf", 21), fill=TXT, anchor="lm")
        d.text((px1 - 46, y + 37), "R$ " + valor, font=fonte("DejaVuSans-Bold.ttf", 21), fill=TXT, anchor="rm")
        y += 84

    d.rounded_rectangle([px0 + 30, y + 4, px1 - 30, y + 70], radius=16, fill=LIME)
    d.text((px0 + 50, y + 37), "Total", font=fonte("DejaVuSans-Bold.ttf", 21), fill=BG, anchor="lm")
    d.text((px1 - 50, y + 37), "R$ 130,10", font=fonte("DejaVuSans-Bold.ttf", 23), fill=BG, anchor="rm")

    img.save(RAIZ / "og-image.jpg", quality=88, optimize=True)


def recibo():
    """Recibo sintético, texto nítido, para o teste de OCR."""
    W, H = 760, 1080
    img = Image.new("RGB", (W, H), (250, 250, 248))
    d = ImageDraw.Draw(img)
    mono = fonte("DejaVuSansMono-Bold.ttf", 30)
    mono2 = fonte("DejaVuSansMono.ttf", 30)
    tit = fonte("DejaVuSansMono-Bold.ttf", 38)

    d.text((W // 2, 60), "BAR DO ZE", font=tit, fill=(20, 20, 20), anchor="mm")
    d.text((W // 2, 104), "Rua das Flores, 120", font=fonte("DejaVuSansMono.ttf", 22), fill=(60, 60, 60), anchor="mm")
    d.line([(40, 140), (W - 40, 140)], fill=(120, 120, 120), width=2)

    linhas = [
        "2x Caipirinha 12,45 24,90",
        "1x Porcao de fritas 32,50",
        "3x Chopp claro 11,00 33,00",
        "1x Bolinho de bacalhau 18,00",
        "2x Agua mineral 2,50 5,00",
    ]
    y = 200
    for ln in linhas:
        d.text((60, y), ln, font=mono, fill=(15, 15, 15))
        y += 62

    d.line([(40, y + 20), (W - 40, y + 20)], fill=(120, 120, 120), width=2)
    y += 70
    d.text((60, y), "Subtotal", font=mono2, fill=(30, 30, 30))
    d.text((W - 60, y), "118,40", font=mono2, fill=(30, 30, 30), anchor="ra")
    y += 56
    d.text((60, y), "Gorjeta 10%", font=mono2, fill=(30, 30, 30))
    d.text((W - 60, y), "11,84", font=mono2, fill=(30, 30, 30), anchor="ra")
    y += 70
    d.text((60, y), "TOTAL", font=tit, fill=(10, 10, 10))
    d.text((W - 60, y), "130,24", font=tit, fill=(10, 10, 10), anchor="ra")
    y += 90
    d.text((W // 2, y), "Obrigado, volte sempre!", font=fonte("DejaVuSansMono.ttf", 24), fill=(70, 70, 70), anchor="mm")

    img.save(RAIZ / "tools" / "recibo_teste.png")


if __name__ == "__main__":
    og()
    recibo()
    print("og-image.jpg e tools/recibo_teste.png gerados")
