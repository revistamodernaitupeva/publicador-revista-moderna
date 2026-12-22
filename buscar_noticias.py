"""Busca notícias nas fontes do Alto Uruguai e de Itupeva/região (usado pelo workflow "Buscar noticias").

Assim o Claude consegue montar as matérias sem depender do computador do dono:
o robô lê os sites e grava o resultado na pasta noticias/.

Modos (variável BUSCA_MODO):
  listas   -> noticias/listas.json com as matérias mais recentes de cada fonte
  materias -> noticias/materias.json com texto, data e foto de cada endereço em BUSCA_URLS
              (endereços separados por espaço ou quebra de linha, no máximo 25)

Grupos (variável BUSCA_GRUPO):
  altouruguai (padrão) -> fontes do Alto Uruguai; arquivos listas.json e materias.json
  itupeva              -> fontes de Itupeva, Jundiaí, região e Brasil; arquivos
                          listas_itupeva.json e materias_itupeva.json
  valinhosvinhedo      -> fontes de Valinhos e Vinhedo; arquivos
                          listas_valinhosvinhedo.json e materias_valinhosvinhedo.json

Pedido por arquivo (alternativa ao disparo por API): se BUSCA_MODO vier vazio, lê
pedidos/buscar.json -> {"modo": "listas|materias", "grupo": "itupeva", "urls": ["..."]}

Só acessa endereços https dos domínios em config.json ("dominios_noticias").
Usa apenas a biblioteca padrão do Python.
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

cfg = json.load(open("config.json", encoding="utf-8"))
DOMINIOS = [d.lower() for d in cfg.get("dominios_noticias", [])]
UA = {"User-Agent": "Mozilla/5.0 (publicador Revista Moderna)"}
LIMITE = 5 * 1024 * 1024
UA_NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
                "Accept-Language": "pt-BR,pt;q=0.9"}

FONTES = {
    # ---- Alto Uruguai
    "V": {"grupo": "altouruguai", "nome": "Jornal Boa Vista", "tipo": "wp", "base": "https://jornalboavista.com.br"},
    "A": {"grupo": "altouruguai", "nome": "Rádio Aratiba", "tipo": "wp", "base": "https://www.radioaratiba.com.br"},
    "B": {"grupo": "altouruguai", "nome": "Jornal Bom Dia", "tipo": "html", "base": "https://www.jornalbomdia.com.br",
          "home": "https://www.jornalbomdia.com.br/", "padrao": r"/noticia/(\d+)/[^\"'#?\s<>]+"},
    "O": {"grupo": "altouruguai", "nome": "O Alto Uruguai", "tipo": "html", "base": "https://www.oaltouruguai.com.br",
          "home": "https://www.oaltouruguai.com.br/", "padrao": r"/noticia/[a-z0-9-]+/"},
    "C": {"grupo": "altouruguai", "nome": "Rádio Comunidade FM 105.9", "tipo": "html", "base": "https://www.comunidadeviadutos.com.br",
          "home": "https://www.comunidadeviadutos.com.br/site/", "padrao": r"/site/noticia/[^\"'#?\s<>]+/(\d+)"},
    # ---- Itupeva, Jundiaí, região e Brasil
    "J": {"grupo": "itupeva", "nome": "Prefeitura de Jundiaí", "tipo": "wp", "base": "https://jundiai.sp.gov.br/noticias"},
    "TI": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Itupeva", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
           "consulta": "&search=Itupeva&orderby=date&order=desc",
           "home": "https://tribunadejundiai.com.br/cidades/itupeva/", "padrao": "generico"},
    "T": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí", "tipo": "wp", "base": "https://tribunadejundiai.com.br"},
    "P": {"grupo": "itupeva", "nome": "Prefeitura de Itupeva", "tipo": "wp", "base": "https://itupeva.sp.gov.br",
          "home": "https://itupeva.sp.gov.br/", "padrao": "generico"},
    "JJ": {"grupo": "itupeva", "nome": "Jornal de Jundiaí (Sampi)", "tipo": "html", "base": "https://www.sampi.net.br",
           "home": "https://www.sampi.net.br/jundiai", "padrao": r"/jundiai/noticias/\d+/[a-z0-9-]+/\d{4}/\d{2}/",
           "ordem": r"/noticias/(\d+)/"},
    "CB": {"grupo": "itupeva", "nome": "Prefeitura de Cabreúva", "tipo": "html", "base": "https://cabreuva.sp.gov.br",
           "home": "https://cabreuva.sp.gov.br/", "padrao": "generico"},
    "LV": {"grupo": "itupeva", "nome": "Prefeitura de Louveira", "tipo": "html", "base": "https://louveira.sp.gov.br",
           "home": "https://louveira.sp.gov.br/", "padrao": "generico"},
    "TL": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – falecimentos e pesar", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
           "consulta": "&search=falecimento", "home": "https://tribunadejundiai.com.br/", "padrao": "generico"},
    "J2": {"grupo": "itupeva", "nome": "Prefeitura de Jundiaí – nota de pesar", "tipo": "wp", "base": "https://jundiai.sp.gov.br/noticias",
           "consulta": "&search=pesar"},
    "G": {"grupo": "itupeva", "nome": "Agência Brasil", "tipo": "html", "base": "https://agenciabrasil.ebc.com.br",
          "home": "https://agenciabrasil.ebc.com.br/ultimas", "padrao": r"/[a-z-]+/noticia/\d{4}-\d{2}/[a-z0-9-]+"},
    # ---- Itupeva: fontes novas (dez/2026) – mais engajamento: gente, conquistas, negócios, serviços
    "TE": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Empreenda (negócios e gente)", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
           "categoria": "empreenda"},
    "TV": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Vagas e concursos", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
           "categoria": "empregos"},
    "TLV": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Louveira", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
            "categoria": "louveira"},
    "TVP": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Várzea Paulista", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
            "categoria": "varzea-paulista"},
    "TCL": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Campo Limpo Paulista", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
            "categoria": "campo-limpo-paulista"},
    "TJA": {"grupo": "itupeva", "nome": "Tribuna de Jundiaí – Jarinu", "tipo": "wp", "base": "https://tribunadejundiai.com.br",
            "categoria": "jarinu"},
    "G1": {"grupo": "itupeva", "nome": "g1 Sorocaba e Jundiaí (só texto; fotos do g1 NÃO podem ser usadas)", "tipo": "rss",
           "home": "https://g1.globo.com/rss/g1/sp/sorocaba-jundiai/"},
    "SP": {"grupo": "itupeva", "nome": "Agência SP (Governo do Estado)", "tipo": "wp", "base": "https://www.agenciasp.sp.gov.br",
           "home": "https://www.agenciasp.sp.gov.br/", "padrao": "generico"},
    "PC": {"grupo": "itupeva", "nome": "Portal da Cidade Cabreúva", "tipo": "html", "base": "https://cabreuva.portaldacidade.com",
           "home": "https://cabreuva.portaldacidade.com/", "padrao": "generico"},
    "PT": {"grupo": "itupeva", "nome": "Pop TV (muita matéria policial: só usar serviço, gente e cidade)", "tipo": "wp", "base": "https://poptvweb.com.br",
           "home": "https://poptvweb.com.br/", "padrao": "generico"},
    # ---- Valinhos e Vinhedo
    "FV": {"grupo": "valinhosvinhedo", "nome": "Folha de Valinhos", "tipo": "wp", "base": "https://www.folhadevalinhos.com.br",
           "consulta": "&search=Valinhos&orderby=date&order=desc",
           "home": "https://www.folhadevalinhos.com.br/", "padrao": "generico"},
    "PF": {"grupo": "valinhosvinhedo", "nome": "Pé de Figo", "tipo": "wp", "base": "https://pedefigo.com",
           "home": "https://pedefigo.com/", "padrao": "generico"},
    "PV": {"grupo": "valinhosvinhedo", "nome": "Prefeitura de Valinhos", "tipo": "html", "base": "https://www.valinhos.sp.gov.br",
           "home": "https://www.valinhos.sp.gov.br/portal/noticias", "padrao": r"/portal/noticias/0/3/\d+/[a-z0-9-]+",
           "ordem": r"/0/3/(\d+)/"},
    "JV": {"grupo": "valinhosvinhedo", "nome": "Jornal de Vinhedo", "tipo": "wp", "base": "https://jornaldevinhedo.com.br",
           "home": "https://jornaldevinhedo.com.br/", "padrao": "generico"},
    "CV": {"grupo": "valinhosvinhedo", "nome": "Canal Vinhedo (Canal Estado)", "tipo": "html", "base": "https://www.canalestado.com.br",
           "home": "https://www.canalestado.com.br/portal/vinhedo", "padrao": r"/noticia/[a-z0-9-]+-[0-9a-f]{8}$"},
    "PH": {"grupo": "valinhosvinhedo", "nome": "Prefeitura de Vinhedo", "tipo": "html", "base": "https://www.vinhedo.sp.gov.br",
           "home": "https://www.vinhedo.sp.gov.br/portal/noticias", "padrao": r"/portal/noticias/0/3/\d+/[a-z0-9-]+",
           "ordem": r"/0/3/(\d+)/"},
    "TV": {"grupo": "valinhosvinhedo", "nome": "Jornal Terceira Visão", "tipo": "wp", "base": "https://jtv.com.br",
           "home": "https://jtv.com.br/", "padrao": "generico"},
    "EX": {"grupo": "valinhosvinhedo", "nome": "Grupo Expresso News", "tipo": "html", "base": "https://grupoexpressonews.com.br",
           "home": "https://grupoexpressonews.com.br/", "padrao": r"Publicacao\.aspx\?id=\d+$",
           "ordem": r"id=(\d+)"},
}


FONTES.update({'PCJ': {'grupo': 'cajamar', 'nome': 'Prefeitura de Cajamar', 'tipo': 'wp', 'base': 'https://cajamar.sp.gov.br/noticias', 'home': 'https://cajamar.sp.gov.br/noticias/', 'padrao': 'generico'}, 'CMC1': {'grupo': 'cajamar', 'nome': 'Camara cajamar.sp.leg.br', 'tipo': 'wp', 'base': 'https://www.cajamar.sp.leg.br', 'home': 'https://www.cajamar.sp.leg.br/', 'padrao': 'generico'}, 'CMC2': {'grupo': 'cajamar', 'nome': 'Camara camaracajamar.sp.gov.br', 'tipo': 'wp', 'base': 'https://www.camaracajamar.sp.gov.br', 'home': 'https://www.camaracajamar.sp.gov.br/', 'padrao': 'generico'}, 'CMC3': {'grupo': 'cajamar', 'nome': 'Camara cmdc', 'tipo': 'wp', 'base': 'https://www.cmdc.sp.gov.br', 'home': 'https://www.cmdc.sp.gov.br/', 'padrao': 'generico'}, 'DR': {'grupo': 'cajamar', 'nome': 'Destaque Regional', 'tipo': 'wp', 'base': 'https://destaqueregional.com.br', 'home': 'https://destaqueregional.com.br/', 'padrao': 'generico'}, 'CG': {'grupo': 'cajamar', 'nome': 'Cajamar Gerais', 'tipo': 'wp', 'base': 'https://www.cajamargerais.com.br', 'home': 'https://www.cajamargerais.com.br/', 'padrao': '/news/[a-z0-9-]+'}, 'DO': {'grupo': 'cajamar', 'nome': 'Jornal Digital da Regiao Oeste', 'tipo': 'wp', 'base': 'https://jornaldigitaldaregiaooeste.com.br', 'home': 'https://jornaldigitaldaregiaooeste.com.br/cajamar/', 'padrao': 'generico', 'categoria': 'cajamar'}, 'RN': {'grupo': 'cajamar', 'nome': 'RNews', 'tipo': 'wp', 'base': 'https://rnews.com.br', 'home': 'https://rnews.com.br/rnews-cidades/cajamar/', 'padrao': 'generico', 'consulta': '&search=Cajamar&orderby=date&order=desc'}, 'FR': {'grupo': 'cajamar', 'nome': 'Fala Regional', 'tipo': 'wp', 'base': 'https://falaregional.com.br', 'home': 'https://falaregional.com.br/', 'padrao': 'generico', 'consulta': '&search=Cajamar&orderby=date&order=desc'}, 'PI': {'grupo': 'cajamar', 'nome': 'Jornal Primeira Impressao', 'tipo': 'wp', 'base': 'https://www.jornalprimeiraimpressao.net', 'home': 'https://www.jornalprimeiraimpressao.net/', 'padrao': '/post/'}, 'JRG': {'grupo': 'cajamar', 'nome': 'Jornal da Regiao', 'tipo': 'wp', 'base': 'https://jr.jor.br', 'home': 'https://jr.jor.br/category/cidades/cajamar/', 'padrao': 'generico', 'categoria': 'cajamar'}, 'TCJ': {'grupo': 'cajamar', 'nome': 'Tribuna de Jundiai - Cajamar', 'tipo': 'wp', 'base': 'https://tribunadejundiai.com.br', 'home': 'https://tribunadejundiai.com.br/cidades/cajamar/', 'padrao': 'generico', 'categoria': 'cajamar'}, 'N3': {'grupo': 'cajamar', 'nome': 'Portal Noticia 360', 'tipo': 'wp', 'base': 'https://portalnoticia360.com.br', 'home': 'https://portalnoticia360.com.br/', 'padrao': 'generico'}, 'MR': {'grupo': 'cajamar', 'nome': 'Metropole Regional', 'tipo': 'wp', 'base': 'https://metropoleregional.com.br', 'home': 'https://metropoleregional.com.br/', 'padrao': 'generico'}, 'CB2': {'grupo': 'cajamar', 'nome': 'Cimbaju', 'tipo': 'wp', 'base': 'https://cimbaju.com.br', 'home': 'https://cimbaju.com.br/', 'padrao': 'generico'}, 'SPC': {'grupo': 'cajamar', 'nome': 'Agencia SP - Cajamar', 'tipo': 'wp', 'base': 'https://www.agenciasp.sp.gov.br', 'home': 'https://www.agenciasp.sp.gov.br/', 'padrao': 'generico', 'consulta': '&search=Cajamar&orderby=date&order=desc'}, 'PCA': {'grupo': 'cajamar', 'nome': 'Prefeitura de Caieiras', 'tipo': 'wp', 'base': 'https://www.caieiras.sp.gov.br', 'home': 'https://www.caieiras.sp.gov.br/', 'padrao': 'generico'}, 'PFR': {'grupo': 'cajamar', 'nome': 'Prefeitura de Franco da Rocha', 'tipo': 'wp', 'base': 'https://www.francodarocha.sp.gov.br', 'home': 'https://www.francodarocha.sp.gov.br/', 'padrao': 'generico'}, 'PSP': {'grupo': 'cajamar', 'nome': 'Prefeitura de Santana de Parnaiba', 'tipo': 'wp', 'base': 'https://www.santanadeparnaiba.sp.gov.br', 'home': 'https://www.santanadeparnaiba.sp.gov.br/', 'padrao': 'generico'}})


def autorizado(url):
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == d or host.endswith("." + d) for d in DOMINIOS)


def baixar(url):
    if not autorizado(url):
        raise ValueError(f"domínio não autorizado: {url}")
    p = urllib.parse.urlsplit(url)
    caminho = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/%:@,=+")
    url = urllib.parse.urlunsplit((p.scheme, p.netloc, caminho, p.query, ""))
    for cab in (UA, UA_NAVEGADOR):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=40) as r:
                if not autorizado(r.geturl()):
                    raise ValueError(f"redirecionou para domínio não autorizado: {r.geturl()}")
                dados = r.read(LIMITE + 1)
                cs = r.headers.get_content_charset() or "utf-8"
            return dados[:LIMITE].decode(cs, errors="replace")
        except urllib.error.HTTPError as e:
            if e.code != 403 or cab is UA_NAVEGADOR:
                raise


def limpa(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


class Pagina(HTMLParser):
    """Extrai metadados og:/article: e o texto dos parágrafos."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.pars, self.links = {}, [], []
        self._p, self._a, self._buf, self._abuf, self._href = 0, 0, [], [], None
        self._skip = 0
        self._cred, self._credtag = [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img" and a.get("data-echo") and "foto_grande" not in self.meta:
            self.meta["foto_grande"] = a["data-echo"]
        cls = a.get("class") or ""
        if "credito" in cls and not self._credtag and "credito" not in self.meta:
            self._credtag, self._cred = tag, []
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
        if self._credtag and tag == self._credtag:
            self.meta["credito"] = re.sub(r"\s+", " ", "".join(self._cred)).strip()
            self._credtag = None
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
        if self._credtag:
            self._cred.append(d)
        if self._p:
            self._buf.append(d)
        if self._a:
            self._abuf.append(d)


def links_genericos(pg, home):
    """Para sites desconhecidos: links do mesmo site cujo último trecho parece título de matéria."""
    host = urllib.parse.urlsplit(home).hostname.replace("www.", "")
    vistos = {}
    for href, txt in pg.links:
        u = urllib.parse.urljoin(home, href).split("#")[0].split("?")[0]
        p = urllib.parse.urlsplit(u)
        if not (p.hostname or "").replace("www.", "").endswith(host):
            continue
        partes = [x for x in p.path.split("/") if x]
        if not partes or "." in partes[-1]:
            continue
        ult = partes[-1]
        if ult.count("-") < 3 or ult in ("page",) or any(x in ("categoria", "category", "tag", "autor", "author", "page") for x in partes):
            continue
        if len(txt) < 15 and u in vistos:
            continue
        if u not in vistos or len(txt) > len(vistos[u]):
            vistos[u] = txt
    return vistos


def lista_html(f, k):
    pg = Pagina()
    pg.feed(baixar(f["home"]))
    if f.get("padrao") == "generico":
        vistos = links_genericos(pg, f["home"])
    else:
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
    elif f.get("ordem"):  # id numérico definido pela fonte: mais novo primeiro
        def num2(u):
            m = re.search(f["ordem"], u)
            return int(m.group(1)) if m else 0
        itens.sort(key=lambda i: num2(i["url"]), reverse=True)
    return itens[:40]


def lista_rss(f):
    """Feed RSS: título, endereço e data de cada item."""
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    raiz = ET.fromstring(baixar(f["home"]).encode("utf-8"))
    itens = []
    for it in raiz.iter("item"):
        d = it.findtext("pubDate") or ""
        try:
            d = parsedate_to_datetime(d).isoformat()
        except Exception:
            pass
        itens.append({"data": d, "titulo": limpa(it.findtext("title")), "url": (it.findtext("link") or "").strip()})
    return itens[:40]


def listas(grupo):
    saida = {}
    for k, f in FONTES.items():
        if f.get("grupo") != grupo:
            continue
        itens = []
        try:
            if f["tipo"] == "rss":
                itens = lista_rss(f)
            elif f["tipo"] == "wp":
                try:
                    consulta = f.get("consulta", "")
                    if f.get("categoria"):
                        cats = json.loads(baixar(f["base"] + "/wp-json/wp/v2/categories?_fields=id,slug&slug=" + f["categoria"]))
                        if not cats:
                            raise ValueError(f"categoria {f['categoria']} não encontrada")
                        consulta += f"&categories={cats[0]['id']}"
                    dados = json.loads(baixar(f["base"] + "/wp-json/wp/v2/posts?per_page=40&_fields=id,date,link,title" + consulta))
                    itens = [{"data": p["date"], "titulo": limpa(p["title"]["rendered"]), "url": p["link"]} for p in dados]
                except Exception as e:
                    if not f.get("home"):
                        raise
                    itens = lista_html(f, k)
                    if itens:
                        itens.insert(0, {"aviso": f"API WordPress indisponível ({e}); lista lida da página inicial"})
            else:
                itens = lista_html(f, k)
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


def texto_blocos(bruto):
    """Plano B quando a página não usa <p>: quebra nos blocos (div, br, li...) e fica com os trechos longos."""
    b = re.sub(r"<(script|style|nav|header|footer|form)[\s\S]*?</\1>", " ", bruto, flags=re.I)
    partes = re.split(r"<(?:/?(?:div|br|li|h[1-6]|section|article|td|tr|span)[^>]*)>", b, flags=re.I)
    vistos, out = set(), []
    for x in partes:
        t = limpa(x)
        if len(t) > 80 and t not in vistos:
            vistos.add(t)
            out.append(t)
    return "\n".join(out)


def materia_html(url):
    pg = Pagina()
    bruto = baixar(url)
    pg.feed(bruto)
    if not pg.pars:
        pg.pars = [texto_blocos(bruto)] if texto_blocos(bruto) else []
    data = pg.meta.get("article:published_time") or pg.meta.get("og:updated_time")
    r = {"titulo": pg.meta.get("og:title"), "data": data,
         "foto": pg.meta.get("foto_grande") or pg.meta.get("og:image"),
         "texto": "\n".join(pg.pars)}
    if pg.meta.get("credito"):
        r["foto_credito"] = pg.meta["credito"]
    return r


def materias(urls):
    out = []
    for url in urls:
        try:
            sem_www = lambda u: u.replace("://www.", "://")
            wp = next((f for f in FONTES.values() if f["tipo"] == "wp" and sem_www(url).startswith(sem_www(f["base"]) + "/")), None)
            try:
                if not wp:
                    raise LookupError("sem API WordPress")
                r = materia_wp(wp["base"], url)
            except Exception:
                r = materia_html(url)
            r["url"] = url
            out.append(r)
            print(f"OK {url} ({len(r['texto'])} caracteres)")
        except Exception as e:
            out.append({"url": url, "erro": str(e)})
            print(f"ERRO {url}: {e}")
    return out


def main():
    modo = os.environ.get("BUSCA_MODO", "").strip()
    grupo = os.environ.get("BUSCA_GRUPO", "").strip() or "altouruguai"
    urls_txt = os.environ.get("BUSCA_URLS", "")
    if not modo and os.path.exists("pedidos/buscar.json"):
        ped = json.load(open("pedidos/buscar.json", encoding="utf-8"))
        modo = ped.get("modo", "listas")
        grupo = ped.get("grupo", grupo)
        urls_txt = " ".join(ped.get("urls", []))
    modo = modo or "listas"
    sufixo = "" if grupo == "altouruguai" else "_" + grupo
    os.makedirs("noticias", exist_ok=True)
    agora = datetime.now(timezone.utc).isoformat()
    if modo == "listas" and grupo == "cajamar":
        import subprocess
        ls = {}
        for u in ["https://www.metropoleregional.com.br/noticias/noticias/cajamar","https://www.camaracajamar.sp.gov.br/central-de-noticias","https://www.camaracajamar.sp.gov.br/noticias/","https://portalnoticia360.com.br/sitemap.xml","https://www.caieiras.sp.gov.br/?id=central-noticia"]:
            try:
                h = baixar(u)
                pg = Pagina(); pg.feed(h)
                t = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
                ls[u] = {"titulo": limpa(t.group(1)) if t else None, "tam": len(h), "links": pg.links, "ini": h[:6000]}
                hs = [urllib.parse.urljoin(u, x) for x, _ in pg.links]
                cand = [x for x in dict.fromkeys(hs) if re.search(r"/noticias?/.*-.*-.*-|/central-de-noticias/.+|/noticia/|id=(?:noticia|central-noticia)&|[?&]noticia=", x)][:3]
                ls[u]["amostra"] = materias(cand)
            except Exception as e:
                ls[u] = {"erro": str(e)}
        p = json.loads(baixar("https://cajamar.sp.gov.br/noticias/wp-json/wp/v2/posts?per_page=4"))
        ls["PCJ"] = [{"link": x["link"], "fm": x.get("featured_media"), "imgs": re.findall(r'<(?:img|a)[^>]+(?:src|href)="([^"]+[.](?:jpe?g|png|webp))"', x["content"]["rendered"])[:5]} for x in p]
        json.dump(ls, open("noticias/teste3_cajamar.json", "w"), ensure_ascii=False, indent=1)
        return
    if modo == "listas":
        res = {"gerado_em": agora, "grupo": grupo, "fontes": listas(grupo)}
        destino = f"noticias/listas{sufixo}.json"
    elif modo == "materias":
        urls = [u for u in re.split(r"[\s,]+", urls_txt) if u][:25]
        if not urls:
            sys.exit("Informe os endereços em BUSCA_URLS.")
        res = {"gerado_em": agora, "grupo": grupo, "materias": materias(urls)}
        destino = f"noticias/materias{sufixo}.json"
    else:
        sys.exit("Modo inválido: use listas ou materias.")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("Gravado em", destino)


if __name__ == "__main__":
    main()
