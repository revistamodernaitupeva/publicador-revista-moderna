"""Baixa a foto de uma matéria para a pasta fotos/ (usado pelo workflow "Baixar foto").

Só aceita endereços https dos domínios listados em config.json ("dominios_foto"),
só aceita imagens (jpg, png, webp) e no máximo 15 MB.
Entrada pelas variáveis de ambiente FOTO_URL e FOTO_NOME.
Alternativa: se FOTO_URL vier vazio, lê pedidos/foto.json -> {"fotos": [{"url": "...", "nome": "..."}]}
(até 12 fotos; erros de uma foto não impedem as outras).
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

LIMITE = 15 * 1024 * 1024
TIPOS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

cfg = json.load(open("config.json", encoding="utf-8"))
dominios = [d.lower() for d in cfg.get("dominios_foto", [])]



def baixar_uma(url, nome):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}", nome):
        raise ValueError("Nome inválido: use só letras minúsculas, números e hífen.")
    partes = urllib.parse.urlsplit(url)
    host = (partes.hostname or "").lower()
    if partes.scheme != "https":
        raise ValueError("Só endereços https.")
    if not any(host == d or host.endswith("." + d) for d in dominios):
        raise ValueError(f"Domínio não autorizado: {host}. Autorizados: {', '.join(dominios)}")
    # Espaços e acentos no caminho precisam ser codificados
    caminho = urllib.parse.quote(urllib.parse.unquote(partes.path), safe="/%:@,=+")
    url = urllib.parse.urlunsplit((partes.scheme, partes.netloc, caminho, partes.query, ""))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (publicador Revista Moderna)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        final = (urllib.parse.urlsplit(r.geturl()).hostname or "").lower()
        if not any(final == d or final.endswith("." + d) for d in dominios):
            raise ValueError(f"Redirecionou para domínio não autorizado: {final}")
        tipo = r.headers.get_content_type()
        if tipo not in TIPOS:
            raise ValueError(f"Não é imagem aceita: {tipo}")
        dados = r.read(LIMITE + 1)
    if len(dados) > LIMITE:
        raise ValueError("Imagem maior que 15 MB.")
    os.makedirs("fotos", exist_ok=True)
    destino = os.path.join("fotos", nome + TIPOS[tipo])
    with open(destino, "wb") as f:
        f.write(dados)
    print(f"OK {destino} ({len(dados)} bytes)")


url = os.environ.get("FOTO_URL", "").strip()
nome = os.environ.get("FOTO_NOME", "").strip()
if url:
    try:
        baixar_uma(url, nome)
    except Exception as e:
        sys.exit(str(e))
elif os.path.exists("pedidos/foto.json"):
    falhas = 0
    for item in json.load(open("pedidos/foto.json", encoding="utf-8")).get("fotos", [])[:12]:
        try:
            baixar_uma(item["url"].strip(), item["nome"].strip())
        except Exception as e:
            falhas += 1
            print(f"ERRO {item.get('nome')}: {e}")
    if falhas:
        print(f"{falhas} foto(s) com erro (as demais foram baixadas).")
else:
    sys.exit("Informe FOTO_URL e FOTO_NOME ou pedidos/foto.json.")
