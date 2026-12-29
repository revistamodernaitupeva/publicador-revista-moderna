#!/usr/bin/env python3
"""Somente leitura: curtidas, comentarios e insights dos posts desde 19/12."""
import json
from pathlib import Path
import publicar as P

out = {}
for conta in ("revistamodernaitupeva", "arevistamoderna"):
    try:
        cfg = P.CONTAS[conta]; tok = P.token_da_conta({"conta": conta}); ig = cfg["instagram_id"]
        midias, after = [], None
        for _ in range(12):
            kw = {"fields": "id,timestamp,like_count,comments_count,media_type,media_product_type,permalink,caption", "limit": 50}
            if after:
                kw["after"] = after
            r = P.api("GET", f"{ig}/media", tok, **kw)
            lote = r.get("data", [])
            midias += [m for m in lote if m.get("timestamp", "") >= "2026-12-19"]
            after = (r.get("paging") or {}).get("cursors", {}).get("after")
            if not lote or not after or lote[-1].get("timestamp", "") < "2026-12-19":
                break
        erro = {}
        for m in midias:
            m["caption"] = (m.get("caption") or "")[:220]
        top = sorted(midias, key=lambda m: (m.get("like_count") or 0) + (m.get("comments_count") or 0), reverse=True)[:12]
        for m in top:
            for k in ("reach", "shares", "saved", "follows", "views"):
                try:
                    m[k] = P.api("GET", f"{m['id']}/insights", tok, metric=k)["data"][0]["values"][0]["value"]
                except Exception as e:
                    erro[k] = str(e)[:160]
        out[conta] = {"perfil": P.api("GET", ig, tok, fields="followers_count"), "erros": erro, "midias": midias}
    except Exception as e:
        out[conta] = {"erro": str(e)[:200]}
Path("relatorio/ultimos10.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
