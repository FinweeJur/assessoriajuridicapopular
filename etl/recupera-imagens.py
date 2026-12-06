"""Testa variantes de URL para cada imagem morta e grava o mapa de recuperação."""
import io
import json
import re
import time
import urllib.request

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
UA = "finweejur/github artur colito (checagem de imagens)"
st = json.load(io.open(RAIZ + r"\dados\imagens-status.json", encoding="utf-8"))
mortas = [u for u, v in st.items() if not v["ok"]]


def variantes(u):
    v = []
    for padrao in (r"/(s\d+|w\d+|h\d+)-h/", r"/(s\d+|w\d+|h\d+)-[a-z]+/"):
        novo = re.sub(padrao, r"/\1/", u)
        if novo != u and novo not in v:
            v.append(novo)
    if "%25" in u:
        v.append(u.replace("%25", "%"))
    return v


def testa(u):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            tipo = (r.headers.get("Content-Type") or "").split(";")[0]
            return r.status in (200, 206) and tipo.startswith("image/")
    except Exception:
        return False


mapa = {}
for i, u in enumerate(mortas, 1):
    achou = ""
    for v in variantes(u):
        if testa(v):
            achou = v
            break
        time.sleep(0.2)
    mapa[u] = achou
    if achou:
        print("[%d/%d] OK %s" % (i, len(mortas), achou[:100]))
    time.sleep(0.25)

io.open(RAIZ + r"\dados\imagens-recuperadas.json", "w", encoding="utf-8", newline="\n").write(
    json.dumps(mapa, ensure_ascii=False, indent=1) + "\n")
ok = sum(1 for v in mapa.values() if v)
print("recuperadas:", ok, "de", len(mapa))
