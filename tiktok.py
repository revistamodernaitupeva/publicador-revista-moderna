#!/usr/bin/env python3
"""TikTok: gera o video de 5 s a partir da arte e publica pela Content Posting API.

Uso local (so gerar o video):
  python3 tiktok.py video ARTE.jpg SAIDA.mp4 "Pergunta final"

No robo, publicar.py chama publicar_tiktok(post) quando o JSON tem o bloco
  "tiktok": {"descricao": "...", "pergunta": "..."}
e os segredos TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET e TIKTOK_REFRESH_TOKEN
estao cadastrados. Sem eles o TikTok e simplesmente ignorado.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
FONTE = RAIZ / "arte" / "anton.ttf"
API = "https://open.tiktokapis.com/v2"
W, H = 1080, 1920
DURACAO = 5
INICIO_CARTAO = 3.75

CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY", "")
CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET", "")
REFRESH_TOKEN = os.environ.get("TIKTOK_REFRESH_TOKEN", "")
# SELF_ONLY enquanto o app nao for auditado; depois PUBLIC_TO_EVERYONE.
PRIVACIDADE = os.environ.get("TIKTOK_PRIVACIDADE", "").strip()


def configurado():
    return bool(CLIENT_KEY and CLIENT_SECRET and REFRESH_TOKEN)


# ---------------------------------------------------------------- video
def _cartao(pergunta, destino):
    """PNG 1080x1920 transparente com a pergunta final (aparece aos 3,75 s)."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(10, 30, 90, 190))
    fonte = ImageFont.truetype(str(FONTE), 84)
    linhas, atual = [], ""
    for palavra in pergunta.split():
        teste = (atual + " " + palavra).strip()
        if d.textlength(teste, font=fonte) <= W - 160:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    alt = 112
    y = (H - alt * len(linhas)) // 2 - 80
    for ln in linhas:
        x = (W - d.textlength(ln, font=fonte)) // 2
        d.text((x, y), ln, font=fonte, fill=(255, 255, 255, 255))
        y += alt
    pequeno = ImageFont.truetype(str(FONTE), 50)
    marca = "Siga @arevistamoderna"
    d.text(((W - d.textlength(marca, font=pequeno)) // 2, y + 70), marca,
           font=pequeno, fill=(255, 214, 0, 255))
    img.save(destino)


def gerar_video(arte, saida, pergunta):
    """MP4 vertical 1080x1920, 5 s, zoom lento, cartao final com a pergunta."""
    arte, saida = Path(arte), Path(saida)
    with tempfile.TemporaryDirectory() as tmp:
        cartao = Path(tmp) / "cartao.png"
        _cartao(pergunta, cartao)
        fc = (
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},boxblur=40:5,eq=brightness=-0.35[bg];"
            f"[0:v]scale={W}:-2[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2-60,"
            f"scale=2160:3840,"
            f"zoompan=z='1+0.08*on/({DURACAO}*30)':d=1:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30[base];"
            f"[base][1:v]overlay=0:0:enable='gte(t,{INICIO_CARTAO})'[v]"
        )
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-loop", "1", "-t", str(DURACAO), "-i", str(arte),
               "-loop", "1", "-t", str(DURACAO), "-i", str(cartao),
               "-filter_complex", fc, "-map", "[v]",
               "-t", str(DURACAO), "-r", "30", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast",
               "-movflags", "+faststart", "-an", str(saida)]
        subprocess.run(cmd, check=True)
    return saida


# ------------------------------------------------------------------ api
def _req(url, dados=None, cab=None, metodo=None, binario=None):
    cab = dict(cab or {})
    corpo = binario
    if dados is not None and binario is None:
        if cab.get("Content-Type", "").startswith("application/x-www-form"):
            corpo = urllib.parse.urlencode(dados).encode()
        else:
            cab.setdefault("Content-Type", "application/json; charset=UTF-8")
            corpo = json.dumps(dados).encode()
    r = urllib.request.Request(url, data=corpo, headers=cab, method=metodo)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            txt = resp.read().decode() or "{}"
            return resp.status, json.loads(txt) if txt.startswith("{") else txt
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"TikTok HTTP {e.code}: {e.read().decode()[:400]}")


def token_acesso():
    _, j = _req(f"{API}/oauth/token/", {
        "client_key": CLIENT_KEY, "client_secret": CLIENT_SECRET,
        "grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN},
        {"Content-Type": "application/x-www-form-urlencoded"})
    if "access_token" not in j:
        raise RuntimeError(f"TikTok: sem access_token: {str(j)[:300]}")
    novo = j.get("refresh_token")
    if novo and novo != REFRESH_TOKEN:
        print("AVISO TikTok: o refresh_token mudou. Atualize o segredo "
              "TIKTOK_REFRESH_TOKEN (o antigo deixa de valer).")
    return j["access_token"]


def publicar_tiktok(post, arte_path):
    """Gera o video, envia e acompanha ate publicar. Retorna dict com o resultado."""
    t = post["tiktok"]
    desc = t.get("descricao") or post["legenda"][:150]
    pergunta = t.get("pergunta") or "E você, o que acha?"
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp) / "video.mp4"
        gerar_video(arte_path, mp4, pergunta)
        tamanho = mp4.stat().st_size
        acesso = token_acesso()
        cab = {"Authorization": f"Bearer {acesso}"}
        _, info = _req(f"{API}/post/publish/creator_info/query/", {}, cab)
        opcoes = info.get("data", {}).get("privacy_level_options", [])
        priv = PRIVACIDADE or t.get("privacidade") or (
            "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opcoes else "SELF_ONLY")
        if opcoes and priv not in opcoes:
            priv = "SELF_ONLY" if "SELF_ONLY" in opcoes else opcoes[0]
        corpo = {
            "post_info": {"title": desc[:2200], "privacy_level": priv,
                          "disable_comment": False, "disable_duet": False,
                          "disable_stitch": False,
                          "video_cover_timestamp_ms": 1000},
            "source_info": {"source": "FILE_UPLOAD", "video_size": tamanho,
                            "chunk_size": tamanho, "total_chunk_count": 1},
        }
        _, ini = _req(f"{API}/post/publish/video/init/", corpo, cab)
        if ini.get("error", {}).get("code") not in (None, "ok"):
            raise RuntimeError(f"TikTok init: {ini['error']}")
        dados = ini["data"]
        _req(dados["upload_url"], cab={
            "Content-Type": "video/mp4", "Content-Length": str(tamanho),
            "Content-Range": f"bytes 0-{tamanho - 1}/{tamanho}"},
            metodo="PUT", binario=mp4.read_bytes())
        for _ in range(30):
            time.sleep(5)
            _, st = _req(f"{API}/post/publish/status/fetch/",
                         {"publish_id": dados["publish_id"]}, cab)
            estado = st.get("data", {}).get("status")
            if estado == "PUBLISH_COMPLETE":
                return {"publish_id": dados["publish_id"], "privacidade": priv,
                        "status": estado}
            if estado == "FAILED":
                raise RuntimeError(f"TikTok falhou: {st['data'].get('fail_reason')}")
        return {"publish_id": dados["publish_id"], "privacidade": priv,
                "status": "PROCESSANDO"}


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "video":
        print(gerar_video(sys.argv[2], sys.argv[3], sys.argv[4]))
    else:
        print(__doc__)
        sys.exit(1)
