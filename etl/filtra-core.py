"""Filtro estrito das fichas do núcleo AJP.

Extensão e pluralismo vinham com resultados generalistas (ginástica, direito
esportivo, comunicação). Regra: só ficam quando o título traz o termo da página
E um termo específico do campo. Exceções preservam variantes legítimas
(Estado plurinacional, constitucionalismo latino-americano, direitos da natureza).
"""
import io
import json
import os
import re
import unicodedata
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados", "teses-bdtd.json")

ESPECIFICOS = ["direito", "juridic", "justica", "assessoria", "advocacia",
               "cidadania", "direitos humanos", "defensoria"]
EXCECOES = ["plurinacional", "constitucionalismo latino",
            "direitos da natureza", "interculturalidade juridica"]


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


d = json.load(io.open(DADOS, encoding="utf-8"))
antes = len(d["itens"])
keep, rem = [], Counter()
for i in d["itens"]:
    t = norm(i["titulo"])
    slug = i["tema_slug"]
    ok = True
    if slug == "extensao":
        ok = ("extensao" in t) and any(x in t for x in ESPECIFICOS)
    elif slug == "pluralismo":
        ok = ("pluralismo" in t) or any(x in t for x in EXCECOES)
    elif slug == "uso-tatico":
        ok = "uso tatico" in t
    if ok:
        keep.append(i)
    else:
        rem[i["tema"]] += 1

d["itens"] = keep
io.open(DADOS, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("antes:", antes, "| depois:", len(keep))
print("removidos:", rem.most_common())
print("por tema:", Counter(i["tema"] for i in keep).most_common())
