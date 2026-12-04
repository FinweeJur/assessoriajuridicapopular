"""Coleta teses e dissertações da BDTD por tema do acervo AJP.

Fonte pública: https://bdtd.ibict.br/vufind/ (IBICT).
Acesso: API JSON em /vufind/api/v1/search — o robots.txt do BDTD libera tudo,
exceto /vufind/Search/ (a busca HTML), que NÃO usamos.

Regras: UA honesta, 1,5 s entre consultas, limite por tema, deduplicação por
título. Saída: dados/teses-bdtd.json
"""
import io
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "dados", "teses-bdtd.json")
UA = "finweejur/github artur colito (pesquisa academica; contato: finweejur@proton.me)"
BASE = "https://bdtd.ibict.br/vufind/api/v1/search"
CAMPOS = ["id", "title", "authors", "summary", "publicationDates", "institutions",
          "urls", "formats", "languages"]
LIMITE_POR_TEMA = 18

TEMAS = [
    ("assessoria", "Assessoria jurídica popular", "assessoria juridica popular"),
    ("advocacia", "Advocacia popular", "advocacia popular"),
    ("achado-na-rua", "Direito Achado na Rua", "direito achado na rua"),
    ("insurgente", "Direito insurgente", "direito insurgente"),
    ("pluralismo", "Pluralismo jurídico", "pluralismo juridico"),
    ("educacao", "Educação popular e direito", "educacao popular direito"),
    ("movimentos", "Movimentos sociais e direito", "movimentos sociais direito"),
    ("terra", "Luta pela terra", "reforma agraria direito"),
    ("moradia", "Moradia e direito à cidade", "direito a cidade moradia"),
    ("barragens", "Barragens e atingidos", "barragens atingidos direitos"),
    ("mineracao", "Mineração e direitos", "mineracao direitos humanos"),
    ("indigenas", "Povos indígenas", "povos indigenas direito"),
    ("quilombolas", "Quilombolas", "quilombolas direito"),
    ("conflitos", "Conflitos fundiários", "conflitos fundiarios"),
]


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


def busca(termo):
    params = [("lookfor", termo), ("type", "AllFields"),
              ("limit", str(LIMITE_POR_TEMA))]
    for c in CAMPOS:
        params.append(("field[]", c))
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def autores(reg):
    aut = reg.get("authors") or {}
    nomes = list((aut.get("primary") or {}).keys())
    for sec in (aut.get("secondary") or []):
        if isinstance(sec, dict):
            nomes.extend(sec.keys())
    if not nomes and aut.get("corporate"):
        nomes = list(aut["corporate"])
    return nomes


def main():
    itens, vistos = [], set()
    for slug, rotulo, termo in TEMAS:
        d = None
        for tentativa in (1, 2, 3):
            try:
                d = busca(termo)
                break
            except Exception as e:
                print("[%s] tentativa %d: %s" % (slug, tentativa, str(e)[:90]))
                time.sleep(4 * tentativa)
        if d is None:
            print("[%s] desistiu" % slug)
            continue
        regs = d.get("records") or []
        novos = 0
        for reg in regs:
            titulo = (reg.get("title") or "").strip()
            if not titulo:
                continue
            chave = norm(titulo)[:90]
            if chave in vistos:
                continue
            fmt = (reg.get("formats") or [""])[0]
            tipo = {"masterThesis": "Dissertação", "doctoralThesis": "Tese"}.get(fmt, "")
            if not tipo:
                continue
            resumos = [x.strip() for x in (reg.get("summary") or []) if x and x.strip()]
            # o primeiro item às vezes é a nota da biblioteca, não o resumo
            resumo = max(resumos, key=len) if resumos else ""
            ano = (reg.get("publicationDates") or [""])[0]
            inst = (reg.get("institutions") or [""])[0]
            rid = reg.get("id") or ""
            if len(resumo) < 120 or not ano:
                continue
            vistos.add(chave)
            itens.append({
                "id": rid,
                "titulo": re.sub(r"\s+", " ", titulo),
                "autores": autores(reg)[:3],
                "ano": ano,
                "instituicao": inst,
                "tipo": tipo,
                "resumo": re.sub(r"\s+", " ", resumo),
                "url": "https://bdtd.ibict.br/vufind/Record/" + rid,
                "tema": rotulo,
                "tema_slug": slug,
            })
            novos += 1
        print("[%s] %d resultados, %d novos (total %d)" % (
            slug, d.get("resultCount"), novos, len(itens)))
        time.sleep(1.6)

    itens.sort(key=lambda x: (-int(x["ano"]) if x["ano"].isdigit() else 0,
                              norm(x["titulo"])))
    json.dump({"gerado_em": "2026-12-04", "fonte": "BDTD/IBICT",
               "url_fonte": "https://bdtd.ibict.br/vufind/",
               "itens": itens},
              io.open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("total:", len(itens), "->", SAIDA)


if __name__ == "__main__":
    main()
