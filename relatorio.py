#!/usr/bin/env python3
"""Coleta metricas dos posts publicados (Instagram e Facebook) e grava
relatorio/metricas.json. Roda no GitHub Actions com os mesmos Secrets do
publicador. Nao grava nenhuma chave no arquivo."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import publicar as P

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "relatorio" / "metricas.json"

IG_METRICAS = ["reach", "views", "saved", "shares", "total_interactions"]
FB_METRICAS = ["post_impressions_unique", "post_clicks"]


def ig_dados(media_id, token):
    d = {}
    try:
        b = P.api("GET", media_id, token,
                  fields="like_count,comments_count,timestamp,media_type,"
                         "media_product_type,permalink")
        d.update({k: b.get(k) for k in ("like_count", "comments_count",
                                         "timestamp", "media_type",
                                         "media_product_type", "permalink")})
    except P.MetaError as e:
        d["erro"] = str(e)[:300]
        return d
    for m in IG_METRICAS:  # uma por vez: se uma nao existir, as outras seguem
        try:
            r = P.api("GET", f"{media_id}/insights", token, metric=m)
            d[m] = r["data"][0]["values"][0]["value"]
        except (P.MetaError, KeyError, IndexError):
            d[m] = None
    return d


def fb_dados(post_id, token):
    d = {}
    try:
        b = P.api("GET", post_id, token,
                  fields="reactions.summary(total_count).limit(0),"
                         "comments.summary(total_count).limit(0),shares")
        d["reacoes"] = b.get("reactions", {}).get("summary", {}).get("total_count")
        d["comentarios"] = b.get("comments", {}).get("summary", {}).get("total_count")
        d["compartilhamentos"] = (b.get("shares") or {}).get("count", 0)
    except P.MetaError as e:
        d["erro"] = str(e)[:300]
    for m in FB_METRICAS:
        try:
            r = P.api("GET", f"{post_id}/insights", token, metric=m)
            d[m] = r["data"][0]["values"][0]["value"]
        except (P.MetaError, KeyError, IndexError):
            d[m] = None
    return d


def main():
    itens = []
    tokens_pagina = {}
    for jf in sorted((RAIZ / "publicados").glob("*.json")):
        post = json.loads(jf.read_text(encoding="utf-8"))
        res = post.get("resultado", {})
        if not ({"instagram", "facebook"} & set(res)):
            continue
        conta = post.get("conta", "itupeva")
        try:
            token = P.token_da_conta(post)
        except P.MetaError as e:
            print(jf.stem, "sem chave:", e)
            continue
        item = {
            "arquivo": jf.stem,
            "conta": conta,
            "tipo": post.get("tipo"),
            "horario": post.get("horario"),
            "fonte": post.get("fonte"),
            "titulo": post.get("titulo") or (post.get("site") or {}).get("titulo")
                      or (post.get("legenda") or "").split("\n")[0][:140],
            "legenda_chars": len(post.get("legenda") or ""),
        }
        ig = res.get("instagram") or {}
        if ig.get("id"):
            item["instagram"] = ig_dados(ig["id"], token)
        fb = res.get("facebook") or {}
        if fb.get("id"):
            _, pagina = P.conta_do_post(post)
            if pagina not in tokens_pagina:
                tokens_pagina[pagina] = P.token_pagina(pagina, token)
            item["facebook"] = fb_dados(fb["id"], tokens_pagina[pagina])
        itens.append(item)
        print(jf.stem, "ok")

    seguidores = {}
    for nome, ig_id in [("itupeva", P.IG_PADRAO)] + [
            (k, v.get("instagram_id")) for k, v in P.CONTAS.items()]:
        try:
            tok = P.token_da_conta({"conta": nome} if nome != "itupeva" else {})
            seguidores[nome] = P.api("GET", ig_id, tok,
                                     fields="followers_count")["followers_count"]
        except (P.MetaError, KeyError):
            seguidores[nome] = None

    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(json.dumps({
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "seguidores_instagram": seguidores,
        "posts": itens,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(itens)} posts gravados em {SAIDA}")


if __name__ == "__main__":
    main()
