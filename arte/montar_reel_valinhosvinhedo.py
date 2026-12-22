#!/usr/bin/env python3
"""Reel vertical (1080x1920, ~12 s) com a MESMA arte do feed de Valinhos e Vinhedo.

Uso: python3 -I arte/montar_reel_valinhosvinhedo.py FOTO SAIDA.mp4 CAPA.jpg \
        "Titulo 80 a 110 caracteres" crop=x0,y0,x1,y1 [seg=12] [alinhar=centro]

- A arte (faixa, logo, titulo e rodape) e identica a do post estatico
  (montar_arte_valinhosvinhedo.py). So a foto se move: zoom suave de 100% a 112%.
- A arte 4:5 fica no centro do quadro 9:16, sobre um fundo desfocado da propria arte.
- Sem musica (evita problema de direitos autorais); a trilha de audio e silenciosa,
  so para o Instagram aceitar o arquivo.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("arte_vv", AQUI / "montar_arte_valinhosvinhedo.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

W, H, FPS = 1080, 1920, 30
AW, AH = A.LARGURA, 1335          # arte 1068x1335
ESC = W / AW                       # arte ampliada para a largura do quadro
OUT_H = int(round(AH * ESC))      # ~1350
Y_ART = (H - OUT_H) // 2


def parse(args):
    opts, resto = {}, []
    for a in args:
        k, sep, v = a.partition("=")
        if sep and k in ("crop", "seg", "alinhar", "tamanho"):
            opts[k] = v
        else:
            resto.append(a)
    return resto, opts


def camada_modelo(titulo, tamanho, centro):
    """Modelo (faixa, logo, rodape) + titulo, como RGBA 1068x1335; a foto fica por baixo."""
    modelo = Image.open(A.TEMPLATE).convert("RGBA")
    cam = modelo.crop((0, 0, AW, AH))
    fonte, linhas, entrelinha = A.ajustar_titulo(titulo, tamanho)
    y = A.TITULO_Y0 + (A.TITULO_Y1 - A.TITULO_Y0 - entrelinha * len(linhas)) // 2
    d = ImageDraw.Draw(cam)
    for ln in linhas:
        x = (AW - fonte.getlength(ln)) / 2 if centro else A.MARGEM
        d.text((x, y), ln, font=fonte, fill=(0, 23, 44, 255))
        y += entrelinha
    return np.array(cam)  # RGBA


def main():
    resto, opts = parse(sys.argv[1:])
    if len(resto) != 4:
        raise SystemExit(__doc__)
    foto_p, saida, capa, titulo = resto
    seg = int(opts.get("seg", 12))
    tamanho = int(opts.get("tamanho", A.TAMANHO_MAX))
    centro = opts.get("alinhar") == "centro"
    img = cv2.imread(foto_p)
    if "crop" in opts:
        x0, y0, x1, y1 = [int(v) for v in opts["crop"].split(",")]
        img = img[y0:y1, x0:x1]
    # recorta a foto na proporcao da area da foto da arte (1068x852)
    ih, iw = img.shape[:2]
    alvo = AW / A.FOTO_H
    if iw / ih > alvo:
        nw = int(ih * alvo)
        xx = (iw - nw) // 2
        img = img[:, xx:xx + nw]
    else:
        nh = int(iw / alvo)
        yy = (ih - nh) // 2
        img = img[yy:yy + nh, :]
    ih, iw = img.shape[:2]

    cam = camada_modelo(titulo, tamanho, centro)
    alfa = cam[:, :, 3:4].astype(np.float32) / 255.0
    rgb = cam[:, :, 2::-1].astype(np.float32)   # RGBA -> BGR
    branco = np.full((AH, AW, 3), 255, np.float32)
    total = seg * FPS

    # fundo desfocado a partir da arte final (foto sem zoom)
    base = branco.copy()
    base[:A.FOTO_H] = cv2.resize(img, (AW, A.FOTO_H), interpolation=cv2.INTER_AREA)
    arte0 = (base * (1 - alfa) + rgb * alfa).astype(np.uint8)
    fundo = cv2.resize(arte0, (W, H), interpolation=cv2.INTER_AREA)
    fundo = cv2.GaussianBlur(cv2.resize(fundo, (W // 6, H // 6)), (0, 0), 7)
    fundo = (cv2.resize(fundo, (W, H)) * 0.5).astype(np.uint8)

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(seg),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", saida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    capa_ok = False
    for i in range(total):
        t = i / (total - 1)
        e = t * t * (3 - 2 * t)
        z = 1.0 + 0.12 * e
        cw, ch = iw / z, ih / z
        cx0, cy0 = (iw - cw) / 2, (ih - ch) * 0.35   # zoom levemente voltado para cima
        M = np.float32([[AW / cw, 0, -cx0 * AW / cw],
                        [0, A.FOTO_H / ch, -cy0 * A.FOTO_H / ch]])
        foto = cv2.warpAffine(img, M, (AW, A.FOTO_H), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE)
        tela = branco.copy()
        tela[:A.FOTO_H] = foto
        arte = (tela * (1 - alfa) + rgb * alfa).astype(np.uint8)
        arte = cv2.resize(arte, (W, OUT_H), interpolation=cv2.INTER_AREA)
        frame = fundo.copy()
        frame[Y_ART:Y_ART + OUT_H] = arte
        if not capa_ok and i >= int(1.6 * FPS):
            cv2.imwrite(capa, frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
            capa_ok = True
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()
    print("ok", saida)


if __name__ == "__main__":
    main()
