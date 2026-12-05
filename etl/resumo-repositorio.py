"""Busca o resumo no repositório de origem quando a BDTD não traz.

Usa o link `acesso` (URL do repositório) já coletado. Extrai, por ordem:
  1. <meta name="citation_abstract">;
  2. <meta name="DC.description.abstract"> (escolhe o mais longo);
  3. <meta property="og:description">;
  4. bloco com classe/id "resumo" ou "abstract".

Respeita robots.txt de cada domínio (cache por host), UA honesta, pausa de
1,2 s e checkpoint a cada 10 registros. Retomável.

Uso:
    python etl/resumo-repositorio.py dados/teses-lutas.json
    python etl/resumo-repositorio.py dados/teses-bdtd.json --limite 20
"""
import argparse
import html
import io
import json
import os
import re
import time
import urllib.parse
import socket
import urllib.request

socket.setdefaulttimeout(15)
import urllib.robotparser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "finweejur/github artur colito (pesquisa academica; contato: finweejur@proton.me)"
MIN_RESUMO = 200
PAUSA = 1.2

META = [
    re.compile(r'<meta[^>]+name=["\']citation_abstract["\'][^>]+content=["\'](.*?)["\']', re.I | re.S),
    re.compile(r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']citation_abstract["\']', re.I | re.S),
    re.compile(r'<meta[^>]+name=["\']DC\.description\.abstract["\'][^>]+content=["\'](.*?)["\']', re.I | re.S),
    re.compile(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', re.I | re.S),
    re.compile(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']', re.I | re.S),
]
BLOCO = re.compile(
    r'<(?:div|section|p)[^>]+(?:class|id)=["\'][^"\']*(?:resumo|abstract)[^"\']*["\'][^>]*>(.*?)</(?:div|section|p)>',
    re.I | re.S)


def limpa(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s or "", flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def extrai_resumo(pagina):
    candidatos = []
    for rx in META:
        for m in rx.finditer(pagina):
            candidatos.append(limpa(m.group(1)))
    for m in BLOCO.finditer(pagina):
        candidatos.append(limpa(m.group(1)))
    # metacitação costuma vir em vários idiomas: fica o mais longo em português
    bons = [c for c in candidatos if len(c) >= MIN_RESUMO]
    if not bons:
        return ""
    pt = [c for c in bons if re.search(r"\b(resumo|este trabalho|esta pesquisa|a presente)\b", c, re.I)]
    return max(pt or bons, key=len)


robots_cache = {}


def permitido(url):
    host = urllib.parse.urlsplit(url).netloc
    if host in robots_cache:
        rp = robots_cache[host]
    else:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request("https://%s/robots.txt" % host, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=10) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:
            rp = None
        robots_cache[host] = rp
    if rp is None:
        return True
    try:
        return rp.can_fetch(UA, url)
    except Exception:
        return True


def busca(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo")
    ap.add_argument("--limite", type=int, default=0)
    args = ap.parse_args()

    caminho = args.arquivo if os.path.isabs(args.arquivo) else os.path.join(RAIZ, args.arquivo)
    d = json.load(io.open(caminho, encoding="utf-8"))
    itens = d["itens"]
    fila = [i for i in itens if len((i.get("resumo") or "").strip()) < MIN_RESUMO and i.get("acesso")]
    if args.limite:
        fila = fila[:args.limite]
    print("sem resumo com link:", len(fila), "de", len(itens))

    achados = 0
    for n, it in enumerate(fila, 1):
        url = it["acesso"]
        if not permitido(url):
            print("[%d/%d] robots bloqueia %s" % (n, len(fila), url[:60]))
            continue
        try:
            pagina = busca(url)
        except Exception as e:
            print("[%d/%d] erro %s %s" % (n, len(fila), url[:50], str(e)[:60]))
            time.sleep(2)
            continue
        resumo = extrai_resumo(pagina)
        if resumo:
            it["resumo"] = resumo
            it["resumo_curto"] = False
            it["resumo_fonte"] = "repositorio"
            achados += 1
            print("[%d/%d] ok %s | %d chars" % (n, len(fila), it["titulo"][:42], len(resumo)))
        else:
            print("[%d/%d] sem resumo no link %s" % (n, len(fila), url[:60]))
        if n % 10 == 0:
            io.open(caminho, "w", encoding="utf-8", newline="\n").write(
                json.dumps(d, ensure_ascii=False, indent=1) + "\n")
            print("  checkpoint", n)
        time.sleep(PAUSA)

    io.open(caminho, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("resumos recuperados:", achados)


if __name__ == "__main__":
    main()
