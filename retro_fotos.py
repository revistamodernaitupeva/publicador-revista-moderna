#!/usr/bin/env python3
"""Somente leitura: baixa as imagens dos 40 posts mais curtidos de 2026 da conta."""
import json, urllib.request
from pathlib import Path
import publicar as P

tok = P.token_da_conta({"conta": "revistamodernaitupeva"})
d = json.loads(Path("relatorio/retrospectiva.json").read_text(encoding="utf-8"))
top = sorted(d["midias"], key=lambda m: m.get("like_count") or 0, reverse=True)[:40]
Path("fotos/retro").mkdir(parents=True, exist_ok=True)
for i, m in enumerate(top, 1):
    try:
        r = P.api("GET", m["id"], tok, fields="media_type,media_url,thumbnail_url,children{media_type,media_url,thumbnail_url}")
        if r.get("media_type") == "CAROUSEL_ALBUM":
            r = r["children"]["data"][0]
        url = r.get("thumbnail_url") or r.get("media_url")
        with urllib.request.urlopen(url, timeout=60) as f:
            Path(f"fotos/retro/{i:02d}.jpg").write_bytes(f.read())
        print(i, "ok")
    except Exception as e:
        print(i, type(e).__name__)
