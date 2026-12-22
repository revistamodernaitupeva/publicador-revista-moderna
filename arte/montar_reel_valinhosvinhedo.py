#!/usr/bin/env python3
"""Reel vertical (1080x1920, ~12 s) da Revista Moderna Valinhos e Vinhedo.

Uso: python3 -I arte/montar_reel_valinhosvinhedo.py FOTO SAIDA.mp4 CAPA.jpg \
        "KICKER" "Titulo 60 a 100 caracteres" crop=x0,y0,x1,y1 [seg=12]

- FOTO: foto original; crop com proporcao livre (a foto e ampliada para
  encher a largura, com zoom suave de 100% para 112%).
- Sem musica (evita problema de direitos autorais); a trilha de audio e
  silenciosa, so para o Instagram aceitar o arquivo.
- Imagem do medalhao "moderna" vem de arte/template_valinhosvinhedo.png.
"""
import subprocess
import sys
import textwrap
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
AZUL = (13, 37, 76)
AMARELO = (255, 205, 0)
PERFIL = "@revistamoderna.valinhosvinhedo"


def parse(args):
    crop, seg = None, 12
    resto = []
    for a in args:
        if a.startswith("crop="):
            crop = [int(v) for v in a[5:].split(",")]
        elif a.startswith("seg="):
            seg = int(a[4:])
        else:
            resto.append(a)
    return resto, crop, seg


def medalhao():
    """Recorta o medalhao 'moderna' do template (circulo no centro da faixa)."""
    t = Image.open(AQUI / "template_valinhosvinhedo.png").convert("RGBA")
    cx, cy, r = 529, 847, 69  # mesmo MEDALHAO de montar_arte_valinhosvinhedo.py
    rec = t.crop((cx - r, cy - r, cx + r, cy + r)).resize((190, 190), Image.LANCZOS)
    m = Image.new("L", rec.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, rec.size[0] - 1, rec.size[1] - 1), fill=255)
    rec.putalpha(m)
    return rec


def camada_texto(kicker, titulo):
    f_k = ImageFont.truetype(str(AQUI / "anton.ttf"), 46)
    f_t = ImageFont.truetype(str(AQUI / "anton.ttf"), 84)
    f_p = ImageFont.truetype(str(AQUI / "anton.ttf"), 40)
    topo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(topo)
    d.rectangle((0, 0, W, 190), fill=AZUL + (255,))
    d.text((60, 70), kicker.upper(), font=f_k, fill=AMARELO + (255,))
    topo.alpha_composite(medalhao().resize((150, 150)), (W - 210, 20))
    # faixa inferior com titulo
    d = ImageDraw.Draw(base)
    linhas = textwrap.wrap(titulo, width=24)[:4]
    alt = 90 + len(linhas) * 100
    y0 = 1690 - alt
    d.rectangle((0, y0, W, 1920), fill=(245, 245, 245, 255))
    d.rectangle((0, 1780, W, 1920), fill=AZUL + (255,))
    for i, ln in enumerate(linhas):
        d.text((60, y0 + 40 + i * 100), ln, font=f_t, fill=AZUL + (255,))
    d.text((60, 1822), PERFIL, font=f_p, fill=(255, 255, 255, 255))
    d.text((W - 360, 1822), "SIGA E COMPARTILHE", font=f_p, fill=AMARELO + (255,))
    return np.array(topo), np.array(base), y0


def sobrepor(frame, camada, alpha=1.0):
    a = (camada[:, :, 3:4].astype(np.float32) / 255.0) * alpha
    rgb = camada[:, :, 2::-1]  # camada em RGB, frame em BGR
    frame[:] = (frame * (1 - a) + rgb * a).astype(np.uint8)


def main():
    resto, crop, seg = parse(sys.argv[1:])
    foto_p, saida, capa, kicker, titulo = resto
    img = cv2.imread(foto_p)
    if crop:
        x0, y0, x1, y1 = crop
        img = img[y0:y1, x0:x1]
    # fundo: a mesma foto desfocada e escurecida, preenchendo tudo
    fundo = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    fundo = cv2.GaussianBlur(cv2.resize(fundo, (W // 4, H // 4)), (0, 0), 9)
    fundo = cv2.resize(fundo, (W, H))
    fundo = (fundo * 0.45).astype(np.uint8)
    ih, iw = img.shape[:2]
    topo, base, ytit = camada_texto(kicker, titulo)
    area_t, area_b = 190, ytit  # a foto vive entre o topo e a faixa do titulo
    area_h = area_b - area_t
    total = seg * FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo", "-t", str(seg),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", saida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    capa_salva = False
    for i in range(total):
        t = i / (total - 1)
        zoom = 1.0 + 0.12 * (t * t * (3 - 2 * t))
        # escala base: encher a largura
        esc = W / iw * zoom
        nw, nh = int(iw * esc), int(ih * esc)
        grande = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        # janela da foto (W x area_h), centro levemente acima do meio
        cx, cy = nw // 2, int(nh * 0.42)
        x0 = max(0, min(nw - W, cx - W // 2))
        y0 = max(0, min(nh - area_h, cy - area_h // 2))
        if nh < area_h:  # foto baixa: preenche o resto com o fundo
            janela = np.zeros((area_h, W, 3), np.uint8)
            off = (area_h - nh) // 2
            janela[off:off + nh] = grande[:, x0:x0 + W]
            janela[:off] = fundo[area_t:area_t + off]
            janela[off + nh:] = fundo[area_t + off + nh:area_b]
        else:
            janela = grande[y0:y0 + area_h, x0:x0 + W]
        frame = fundo.copy()
        frame[area_t:area_b] = janela
        sobrepor(frame, topo, min(1.0, t * 12))
        sobrepor(frame, base, min(1.0, 0.0 + (i / FPS) / 0.6))
        if not capa_salva and i >= int(1.6 * FPS):
            cv2.imwrite(capa, frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
            capa_salva = True
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()
    print("ok", saida)


if __name__ == "__main__":
    main()
