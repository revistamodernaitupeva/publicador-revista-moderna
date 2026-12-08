#!/usr/bin/env python3
"""Fundo 1068x852 so com texto (arte sem foto) para passar em montar_arte.py.

Uso (rodar de dentro de arte/):
  python3 -I fundo_texto.py SAIDA.png "KICKER" "DESTAQUE" "linha 1" "linha 2" "ETIQUETA" [tema]

KICKER    faixa amarela no topo (ex.: "ITUPEVA", "SAUDE", "TRANSITO")
DESTAQUE  texto grande (ex.: "76%", "SABADO 5", "VACINACAO"); ate ~12 letras
linha 1/2 duas linhas de apoio (ate ~32 caracteres cada; use "" se nao precisar)
ETIQUETA  caixa de rodape (ex.: "DE 1 A 7 DE DEZEMBRO"); "" para omitir
tema      azul (padrao), vermelho, verde, laranja, roxo, cinza (nota de falecimento)
Mantem o texto acima de y~740 para nao cobrir o medalhao da logo.
Depois: python3 -I montar_arte.py SAIDA.png arte.jpg "Titulo informativo" ;
        python3 -I foto_site.py SAIDA.png site.jpg
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1068, 852
AQUI = Path(__file__).resolve().parent
TEMAS = {
    "azul": ((18, 70, 150), (28, 45, 100), (255, 214, 0)),
    "vermelho": ((120, 10, 26), (60, 6, 16), (255, 214, 0)),
    "verde": ((10, 100, 60), (6, 55, 40), (255, 214, 0)),
    "laranja": ((200, 80, 10), (120, 40, 8), (255, 255, 255)),
    "roxo": ((90, 30, 140), (45, 15, 80), (255, 214, 0)),
    "cinza": ((70, 74, 82), (28, 30, 36), (225, 225, 225)),
}


def fonte(t):
    return ImageFont.truetype(str(AQUI / "anton.ttf"), t)


def ajustar(d, texto, maximo, largura):
    t = maximo
    while t > 40 and d.textlength(texto, font=fonte(t)) > largura:
        t -= 4
    return fonte(t), t


def main():
    a = sys.argv[1:]
    if len(a) < 6:
        print(__doc__)
        return 1
    saida, kicker, destaque, l1, l2, etiqueta = a[:6]
    c1, c2, cor = TEMAS.get(a[6] if len(a) > 6 else "azul", TEMAS["azul"])
    bg = Image.new("RGB", (W, H))
    px = bg.load()
    for y in range(H):
        for x in range(W):
            t = x / W * 0.4 + y / H * 0.6
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    bg = bg.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    o = ImageDraw.Draw(ov)
    o.ellipse([640, -120, 1160, 400], fill=(255, 255, 255, 22))
    o.ellipse([760, 380, 1180, 800], fill=(cor[0], cor[1], cor[2], 30))
    bg.alpha_composite(ov)
    d = ImageDraw.Draw(bg)
    d.text((60, 60), kicker.upper(), font=fonte(40), fill=cor + (255,))
    fd, tam = ajustar(d, destaque.upper(), 270, W - 120)
    d.text((52, 100), destaque.upper(), font=fd, fill=(255, 255, 255, 255))
    y = 100 + int(tam * 1.4) + 25
    for ln in (l1, l2):
        if ln:
            f, _ = ajustar(d, ln, 58, W - 120)
            d.text((60, y), ln, font=f, fill=(255, 255, 255, 255))
            y += 72
    if etiqueta:
        y += 24
        f, _ = ajustar(d, etiqueta.upper(), 42, 560)
        larg = int(d.textlength(etiqueta.upper(), font=f)) + 52
        d.rounded_rectangle([60, y, 60 + larg, y + 72], radius=14, fill=cor + (255,))
        d.text((86, y + 11), etiqueta.upper(), font=f, fill=c2 + (255,))
    bg.convert("RGB").save(saida)
    print("ok", saida, "texto termina em y~", y + 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
