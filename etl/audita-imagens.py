"""Audita as imagens externas do blogue: 200 com text/html é imagem morta."""
import html
import io
import json
import os
import re
import time
import urllib.request

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
SAIDA = os.path.join(RAIZ, "dados", "imagens-status.json")
UA = "finweejur/github artur colito (checagem de imagens)"

urls = {}
for f in os.listdir(RAIZ):
    if not f.endswith(".html"):
        continue
    t = io.open(os.path.join(RAIZ, f), encoding="utf-8").read()
    for m in re.finditer(r'<img[^>]+src="([^"]+)"', t):
        u = html.unescape(m.group(1))
        if "blogger.googleusercontent" in u or "bp.blogspot" in u:
            urls.setdefault(u, []).append(f)

print("distintas:", len(urls))
resultado = {}
for i, u in enumerate(sorted(urls), 1):
    status, tipo = "erro", ""
    for tentativa in (1, 2):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                status = r.status
                tipo = (r.headers.get("Content-Type") or "").split(";")[0]
                r.read(512)
            break
        except Exception as e:
            status = getattr(e, "code", "erro")
            tipo = str(e)[:60]
            time.sleep(1.5)
    ok = status in (200, 206) and tipo.startswith("image/")
    resultado[u] = {"status": status, "tipo": tipo, "ok": ok, "paginas": urls[u][:5]}
    if not ok:
        print("[%d/%d] MORTA %s %s | %s" % (i, len(urls), status, tipo, u[:90]))
    if i % 25 == 0:
        io.open(SAIDA, "w", encoding="utf-8", newline="\n").write(
            json.dumps(resultado, ensure_ascii=False, indent=1) + "\n")
        print("  checkpoint", i)
    time.sleep(0.35)

io.open(SAIDA, "w", encoding="utf-8", newline="\n").write(
    json.dumps(resultado, ensure_ascii=False, indent=1) + "\n")
mortas = sum(1 for v in resultado.values() if not v["ok"])
print("total:", len(resultado), "| mortas:", mortas)
