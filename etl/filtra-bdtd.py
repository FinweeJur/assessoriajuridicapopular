"""Filtra os registros da BDTD por pertinência ao campo jurídico-social.

A consulta por tema já exige o termo do tema; aqui exigimos também um termo do
campo (direito, justiça, cidadania, conflito, território...) para cortar
trabalhos técnicos que só compartilham a palavra (mineração, barragem).
"""
import io
import json
import os
import re
import unicodedata
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados", "teses-bdtd.json")
MAX_POR_TEMA = 40

# temas em que o próprio nome já é do campo: não exigir termo extra
CORE = {"achado-na-rua", "insurgente", "assessoria", "advocacia",
        "pluralismo", "conflitos"}

CAMPO = [
    "direito", "juridic", "justica", "judicial", "legislac", "constituic",
    "cidadania", "direitos humanos", "conflito", "territorio", "democracia",
    "penal", "trabalhista", "movimento social", "politica publica",
    "assistencia juridica", "defensoria", "advocacia",
]


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


d = json.load(io.open(DADOS, encoding="utf-8"))
itens = d["itens"]
print("antes:", len(itens))

mantidos, cortados = [], 0
for i in itens:
    if i["tema_slug"] in CORE:
        mantidos.append(i)
        continue
    texto = norm(i.get("titulo") + " " + (i.get("resumo") or ""))
    if any(t in texto for t in CAMPO):
        mantidos.append(i)
    else:
        cortados += 1

# limite por tema, priorizando ano mais recente
por_tema = defaultdict(list)
for i in mantidos:
    por_tema[i["tema_slug"]].append(i)
final = []
for slug, lista in por_tema.items():
    lista.sort(key=lambda x: (-int(x["ano"]) if str(x["ano"]).isdigit() else 0,
                              norm(x["titulo"])))
    final.extend(lista[:MAX_POR_TEMA])

final.sort(key=lambda x: (-int(x["ano"]) if str(x["ano"]).isdigit() else 0,
                          norm(x["titulo"])))
d["itens"] = final
io.open(DADOS, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=1) + "\n")

print("cortados por falta de termo do campo:", cortados)
print("mantidos:", len(final), "| por tema:")
for slug, n in sorted(((s, len(l)) for s, l in por_tema.items()), key=lambda x: -x[1]):
    print("  %-22s %d" % (slug, min(n, MAX_POR_TEMA)))
