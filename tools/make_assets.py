#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): planta baixa com
os cômodos coloridos pelos achados reais da demo e lupa de inspeção."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
# cômodo, achados da demo, cor do pior achado
COMODOS = [("REDE", 3, (229, 143, 125)), ("DADOS", 4, (240, 180, 154)),
           ("IDENTIDADE", 1, (229, 143, 125)), ("COMPUTAÇÃO", 2, (229, 143, 125)),
           ("SEGREDOS", 2, (229, 143, 125)), ("GOVERNANÇA", 5, (245, 207, 154))]


def fonte(tamanho):
    for caminho in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(lupa_x, lupa_y):
    img = Image.new("RGB", (W, H), (232, 223, 200))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 28):
        d.line([(x, 0), (x, H)], fill=(214, 203, 172))
    for y in range(0, H, 28):
        d.line([(0, y), (W, y)], fill=(214, 203, 172))
    d.text((36, 22), "ARA 729 · Auditor de Infra", font=fonte(29), fill=(46, 42, 30))
    d.text((36, 58), "planta baixa — inspeção cômodo a cômodo", font=fonte(16), fill=(107, 98, 72))
    # selo de pontuação
    d.rounded_rectangle([610, 20, 788, 66], 6, outline=(138, 46, 34), width=4)
    d.text((628, 32), "0/100 · 17 achados", font=fonte(17), fill=(138, 46, 34))
    x0, y0, cw, ch = 36, 96, 249, 148
    for i, (nome, n, cor) in enumerate(COMODOS):
        x = x0 + (i % 3) * cw
        y = y0 + (i // 3) * ch
        d.rectangle([x, y, x + cw, y + ch], fill=cor, outline=(46, 42, 30), width=6)
        d.text((x + 16, y + 14), nome, font=fonte(17), fill=(46, 42, 30))
        d.text((x + 16, y + 44), str(n), font=fonte(46), fill=(46, 42, 30))
        d.text((x + 16, y + 108), "achado(s)", font=fonte(15), fill=(87, 80, 58))
        # arco da porta
        d.arc([x + cw - 56, y + ch - 56, x + cw + 8, y + ch + 8], 90, 180,
              fill=(46, 42, 30), width=3)
    d.text((36, 420), "crítica 5 · alta 5 · média 4 · baixa 3 · 7 recursos",
           font=fonte(16), fill=(46, 42, 30))
    # lupa de inspeção
    d.ellipse([lupa_x - 42, lupa_y - 42, lupa_x + 42, lupa_y + 42],
              outline=(46, 42, 30), width=7)
    d.line([(lupa_x + 30, lupa_y + 30), (lupa_x + 72, lupa_y + 72)],
           fill=(90, 61, 30), width=13)
    return img


def main():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    cena(300, 250).save(os.path.join(ROOT, "assets", "print.png"))
    quadros = []
    for i in range(12):
        t = i / 11
        quadros.append(cena(140 + 540 * t, 210 + 90 * math.sin(t * math.pi)))
    quadros[0].save(os.path.join(ROOT, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("assets gerados: print.png, demo.gif (12 quadros)")


if __name__ == "__main__":
    main()
