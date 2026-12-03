"""Busca notícias nas fontes do Alto Uruguai (usado pelo workflow "Buscar noticias").

Assim o Claude consegue montar as matérias sem depender do computador do dono:
o robô lê os sites e grava o resultado na pasta noticias/.

Modos (variável BUSCA_MODO):
  listas   -> noticias/listas.json com as matérias mais recentes de cada fonte
  materias -> noticias/materias.json com texto, data e foto de cada endereço em BUSCA_URLS
              (endereços separados por espaço ou quebra de linha, no máximo 25)

Só acessa endereços https dos domínios em config.json ("dominios_noticias").
Usa apenas a biblioteca padrão do Python.
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

cfg = json.load(open("config.json", encoding="utf-8"))
DOMINIOS = [d.lower() for d in cfg.get("dominios_noticias", [])]
UA = {"User-Agent": "Mozilla/5.0 (publicador Revista Moderna)"}
LIMITE = 5 * 1024 * 1024

FONTES = {
    "V": {"nome": "Jornal Boa Vista", "tipo": "wp", "base": "https://jornalboavista.com.br"},
    "A": {"nome": "Rádio Aratiba", "tipo": "wp", "base": "https://www.radioaratiba.com.br"},
    "B": {"nome": "Jornal Bom Dia", "tipo": "html", "base": "https://www.jornalbomdia.com.br",
          "home": "https://www.jornalbomdia.com.br/", "padrao": r"/noticia/(\d+)/[^\"'#?\s<>]+"},
    "O": {"nome": "O Alto Uruguai", "tipo": "html", "base": "https://www.oaltouruguai.com.br",
          "home": "https://www.oaltouruguai.com.br/", "padrao": r"/noticia/[a-z0-9-]+/"},
    "C": {"nome": "Rádio Comunidade FM 105.9", "tipo": "html", "base": "https://www.comunidadeviadutos.com.br",
          "home": "https://www.comunidadeviadutos.com.br/site/", "padrao": r"/site/noticia/[^\"'#?\s<>]+/(\d+)"},
}


def autorizado(url):
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == d or host.endswith("." + d) for d in DOMINIOS)


def baixar(url):
    if not autorizado(url):
        raise ValueError(f"domínio não autorizado: {url}")
    p = urllib.parse.urlsplit(url)
    caminho = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/%")
    url = urllib.parse.urlunsplit((p.scheme, p.netloc, caminho, p.query, ""))
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        if not autorizado(r.geturl()):
            raise ValueError(f"redirecionou para domínio não autorizado: {r.geturl()}")
        dados = r.read(LIMITE + 1)
        cs = r.headers.get_content_charset() or "utf-8"
    return dados[:LIMITE].decode(cs, errors="replace")


def limpa(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


class Pagina(HTMLParser):
    """Extrai metadados og:/article: e o texto dos parágrafos."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.pars, self.links = {}, [], []
        self._p, self._a, self._buf, self._abuf, self._href = 0, 0, [], [], None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k and a.get("content") and k not in self.meta:
                self.meta[k] = a["content"]
        if tag == "p":
            self._p += 1
            self._buf = []
        if tag == "a" and a.get("href"):
            self._a, self._abuf, self._href = 1, [], a["href"]

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag == "p" and self._p:
            self._p -= 1
            t = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if len(t) > 40:
                self.pars.append(t)
        if tag == "a" and self._a:
            self.links.append((self._href, re.sub(r"\s+", " ", "".join(self._abuf)).strip()))
            self._a = 0

    def handle_data(self, d):
        if self._skip:
            return
        if self._p:
            self._buf.append(d)
        if self._a:
            self._abuf.append(d)


def listas():
    saida = {}
    for k, f in FONTES.items():
        itens = []
        try:
            if f["tipo"] == "wp":
                dados = json.loads(baixar(f["base"] + "/wp-json/wp/v2/posts?per_page=40&_fields=id,date,link,title"))
                itens = [{"data": p["date"], "titulo": limpa(p["title"]["rendered"]), "url": p["link"]} for p in dados]
            else:
                pg = Pagina()
                pg.feed(baixar(f["home"]))
                vistos = {}
                for href, txt in pg.links:
                    u = urllib.parse.urljoin(f["home"], href).split("#")[0]
                    if not re.search(f["padrao"], u):
                        continue
                    if u not in vistos or len(txt) > len(vistos[u]):
                        vistos[u] = txt
                itens = [{"titulo": t, "url": u} for u, t in vistos.items()]
                if k in ("B", "C"):  # ids numéricos: mais novo primeiro
                    def num(u):
                        m = re.search(r"/(\d+)(?:/|$)", urllib.parse.urlsplit(u).path)
                        return int(m.group(1)) if m else 0
                    itens.sort(key=lambda i: num(i["url"]), reverse=True)
                itens = itens[:40]
        except Exception as e:
            itens = [{"erro": str(e)}]
        saida[k] = {"fonte": f["nome"], "itens": itens}
        print(f"{k} {f['nome']}: {len(itens)} itens")
    return saida


def materia_wp(base, url):
    slug = [s for s in urllib.parse.urlsplit(url).path.split("/") if s][-1]
    dados = json.loads(baixar(f"{base}/wp-json/wp/v2/posts?slug={urllib.parse.quote(slug)}&_embed=wp:featuredmedia"))
    if not dados:
        raise ValueError("matéria não encontrada na API")
    p = dados[0]
    foto, tam = None, None
    m = (p.get("_embedded") or {}).get("wp:featuredmedia") or []
    if m and isinstance(m[0], dict):
        foto = m[0].get("source_url")
        md = m[0].get("media_details") or {}
        if md.get("width"):
            tam = f"{md['width']}x{md.get('height')}"
    conteudo = re.sub(r"<style[\s\S]*?</style>", " ", p["content"]["rendered"])
    pars = [limpa(x) for x in re.split(r"</p>|<br\s*/?>", conteudo)]
    texto = "\n".join(x for x in pars if len(x) > 1)
    return {"titulo": limpa(p["title"]["rendered"]), "data": p["date"], "foto": foto, "foto_tamanho": tam, "texto": texto}


def materia_html(url):
    pg = Pagina()
    pg.feed(baixar(url))
    data = pg.meta.get("article:published_time") or pg.meta.get("og:updated_time")
    return {"titulo": pg.meta.get("og:title"), "data": data, "foto": pg.meta.get("og:image"),
            "texto": "\n".join(pg.pars)}


def materias(urls):
    out = []
    for url in urls:
        try:
            host = (urllib.parse.urlsplit(url).hostname or "").lower()
            wp = next((f for f in FONTES.values() if f["tipo"] == "wp" and host.endswith(urllib.parse.urlsplit(f["base"]).hostname.replace("www.", ""))), None)
            r = materia_wp(wp["base"], url) if wp else materia_html(url)
            r["url"] = url
            out.append(r)
            print(f"OK {url} ({len(r['texto'])} caracteres)")
        except Exception as e:
            out.append({"url": url, "erro": str(e)})
            print(f"ERRO {url}: {e}")
    return out


def main():
    modo = os.environ.get("BUSCA_MODO", "listas").strip()
    os.makedirs("noticias", exist_ok=True)
    agora = datetime.now(timezone.utc).isoformat()
    if modo == "listas":
        res = {"gerado_em": agora, "fontes": listas()}
        destino = "noticias/listas.json"
    elif modo == "materias":
        urls = [u for u in re.split(r"[\s,]+", os.environ.get("BUSCA_URLS", "")) if u][:25]
        if not urls:
            sys.exit("Informe os endereços em BUSCA_URLS.")
        res = {"gerado_em": agora, "materias": materias(urls)}
        destino = "noticias/materias.json"
    else:
        sys.exit("Modo inválido: use listas ou materias.")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("Gravado em", destino)


if __name__ == "__main__":
    main()
