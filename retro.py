#!/usr/bin/env python3
"""Somente leitura: numeros de 2026 da conta @revistamodernaitupeva para a retrospectiva."""
import json, time
from pathlib import Path
import publicar as P

CONTA = "revistamodernaitupeva"
tok = P.token_da_conta({"conta": CONTA})
ig = P.CONTAS[CONTA]["instagram_id"]
out = {"perfil": P.api("GET", ig, tok, fields="followers_count,media_count,username")}

midias, after = [], None
for _ in range(80):
    kw = {"fields": "id,timestamp,like_count,comments_count,media_type,media_product_type,permalink,caption", "limit": 50}
    if after:
        kw["after"] = after
    r = P.api("GET", f"{ig}/media", tok, **kw)
    lote = r.get("data", [])
    midias += [m for m in lote if m.get("timestamp", "") >= "2026"]
    after = (r.get("paging") or {}).get("cursors", {}).get("after")
    if not lote or not after or lote[-1].get("timestamp", "") < "2026":
        break
for m in midias:
    m["caption"] = (m.get("caption") or "")[:200]

def interacoes(m):
    return (m.get("like_count") or 0) + (m.get("comments_count") or 0)

top = sorted(midias, key=interacoes, reverse=True)[:40]
recentes = sorted(midias, key=lambda m: m["timestamp"], reverse=True)[:100]
for m in {x["id"]: x for x in top + recentes}.values():
    for k in ("reach", "views", "shares", "saved"):
        try:
            m[k] = P.api("GET", f"{m['id']}/insights", tok, metric=k)["data"][0]["values"][0]["value"]
        except (P.MetaError, KeyError, IndexError):
            m[k] = None
agora = int(time.time())
for k in ("reach", "views", "total_interactions", "accounts_engaged"):
    try:
        r = P.api("GET", f"{ig}/insights", tok, metric=k, period="day", metric_type="total_value",
                  since=agora - 29 * 86400, until=agora)
        out["30d_" + k] = r["data"][0]["total_value"]["value"]
    except (P.MetaError, KeyError, IndexError) as e:
        out["30d_" + k] = None
out["midias"] = midias
Path("relatorio/retrospectiva.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(midias), "midias")
