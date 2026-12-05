"""Completa cada registro da BDTD com link do texto e palavras-chave.

A busca da API não devolve `urls` nem todos os assuntos; o endpoint de registro
devolve. Este passo busca registro por registro (158–200 chamadas), com pausa,
checkpoint e retomada.

Uso:
    python etl/completa-bdtd.py            # completa os que faltam
    python etl/completa-bdtd.py --limite 20
"""
import argparse
import io
import json
import os
import re
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados", "teses-lutas.json")
UA = "finweejur/github artur colito (pesquisa academica; contato: finweejur@proton.me)"
BASE = "https://bdtd.ibict.br/vufind/api/v1/record"


def busca(id_registro):
    params = [("id", id_registro), ("field[]", "urls"), ("field[]", "subjects")]
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    regs = d.get("records") or []
    return regs[0] if regs else {}


def limpa_assuntos(subjects):
    saida = []
    for s in subjects or []:
        if isinstance(s, list):
            s = " ".join(str(x) for x in s)
        s = str(s).strip()
        if not s:
            continue
        for parte in re.split(r"\|\||;|\|", s):
            parte = parte.strip(" .")
            if not parte or parte.upper().startswith("CNPQ::"):
                continue
            if 2 < len(parte) < 60 and parte not in saida:
                saida.append(parte)
    return saida[:8]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0)
    args = ap.parse_args()

    d = json.load(io.open(DADOS, encoding="utf-8"))
    itens = d["itens"]
    fila = [i for i in itens if i.get("id") and not i.get("acesso")]
    if args.limite:
        fila = fila[:args.limite]

    print("fila:", len(fila), "de", len(itens))
    feitos = 0
    for i, it in enumerate(fila, 1):
        try:
            reg = busca(it["id"])
        except Exception as e:
            print("[%d/%d] erro %s %s" % (i, len(fila), it["id"][:30], str(e)[:70]))
            time.sleep(3)
            continue
        urls = []
        for u in (reg.get("urls") or []):
            if isinstance(u, dict):
                urls.append(u.get("url") or u.get("desc") or "")
            elif isinstance(u, str):
                urls.append(u)
        urls = [u for u in urls if u.startswith("http")]
        if urls:
            it["acesso"] = urls[0]
            it["urls"] = urls[:3]
        feitos += 1
        if i % 10 == 0:
            io.open(DADOS, "w", encoding="utf-8", newline="\n").write(
                json.dumps(d, ensure_ascii=False, indent=1) + "\n")
            print("  checkpoint em", i)
        time.sleep(1.0)

    io.open(DADOS, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    com_acesso = sum(1 for x in itens if x.get("acesso"))
    com_palavras = sum(1 for x in itens if x.get("palavras_chave"))
    print("completados:", feitos, "| com texto:", com_acesso,
          "| com palavras-chave:", com_palavras, "de", len(itens))


if __name__ == "__main__":
    main()
