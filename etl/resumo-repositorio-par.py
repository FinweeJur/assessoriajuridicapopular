"""Busca resumos nos repositórios em paralelo POR DOMÍNIO.

Cada host recebe no máximo uma requisição a cada 1,2 s; hosts diferentes correm
em paralelo (8 threads). Timeout curto para não travar em repositório lento.
Respeita robots.txt (cache por host) e retoma de onde parou.
"""
import argparse
import concurrent.futures
import html
import io
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import urllib.robotparser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "finweejur/github artur colito (pesquisa academica; contato: finweejur@proton.me)"
MIN_RESUMO = 200
PAUSA_HOST = 1.2
TIMEOUT = 20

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

trava = threading.Lock()
ultimo_host = {}
robots_host = {}


def limpa(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s or "", flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", html.unescape(s)).strip()
    return s


def extrai_resumo(pagina):
    candidatos = []
    for rx in META:
        for m in rx.finditer(pagina):
            candidatos.append(limpa(m.group(1)))
    for m in BLOCO.finditer(pagina):
        candidatos.append(limpa(m.group(1)))
    bons = [c for c in candidatos if len(c) >= MIN_RESUMO]
    if not bons:
        return ""
    pt = [c for c in bons if re.search(r"\b(resumo|este trabalho|esta pesquisa|a presente)\b", c, re.I)]
    return max(pt or bons, key=len)


def robots(host):
    with trava:
        if host in robots_host:
            return robots_host[host]
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request("https://%s/robots.txt" % host,
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            texto = r.read().decode("utf-8", "replace")
        rp.parse(texto.splitlines())
    except Exception:
        rp = None
    with trava:
        robots_host[host] = rp
    return rp


def espera_host(host):
    with trava:
        agora = time.time()
        anterior = ultimo_host.get(host, 0)
        alvo = anterior + PAUSA_HOST
        if alvo > agora:
            dormir = alvo - agora
        else:
            dormir = 0
        ultimo_host[host] = max(agora, alvo)
    if dormir:
        time.sleep(dormir)


def processa(item):
    url = item.get("acesso") or ""
    host = urllib.parse.urlsplit(url).netloc
    if not host:
        return item, ""
    rp = robots(host)
    if rp is not None:
        try:
            if not rp.can_fetch(UA, url):
                return item, "robots"
        except Exception:
            pass
    espera_host(host)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            pagina = r.read().decode("utf-8", "replace")
    except Exception as e:
        return item, "erro"
    resumo = extrai_resumo(pagina)
    if resumo:
        item["resumo"] = resumo
        item["resumo_curto"] = False
        item["resumo_fonte"] = "repositorio"
        return item, "ok"
    return item, "vazio"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    caminho = args.arquivo if os.path.isabs(args.arquivo) else os.path.join(RAIZ, args.arquivo)
    d = json.load(io.open(caminho, encoding="utf-8"))
    fila = [i for i in d["itens"]
            if len((i.get("resumo") or "").strip()) < MIN_RESUMO and i.get("acesso")]
    print("fila:", len(fila), "de", len(d["itens"]))

    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futuros = [ex.submit(processa, it) for it in fila]
        for n, f in enumerate(concurrent.futures.as_completed(futuros), 1):
            item, status = f.result()
            if status == "ok":
                ok += 1
            if n % 20 == 0:
                io.open(caminho, "w", encoding="utf-8", newline="\n").write(
                    json.dumps(d, ensure_ascii=False, indent=1) + "\n")
                print("  %d/%d | resumos: %d" % (n, len(fila), ok))

    io.open(caminho, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("terminou | resumos recuperados:", ok)


if __name__ == "__main__":
    main()
