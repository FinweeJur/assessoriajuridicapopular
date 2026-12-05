"""Coleta teses e dissertações da BDTD por tema do acervo AJP.

Fonte pública: https://bdtd.ibict.br/vufind/ (IBICT).
Acesso: API JSON em /vufind/api/v1/search — o robots.txt do BDTD libera tudo,
exceto /vufind/Search/ (a busca HTML), que NÃO usamos.

Estratégia: consulta em frase (entre aspas) para os temas que são expressão
consagrada, duas páginas por tema e checagem de relevância no título/resumo —
sem isso "direito achado na rua" devolvia dezenas de teses que só citam a
expressão de passagem.

Regras: UA honesta, pausa, deduplicação por título. Saída: dados/teses-bdtd.json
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
SAIDA = os.path.join(RAIZ, "dados", "teses-lutas.json")
UA = "finweejur/github artur colito (pesquisa academica; contato: finweejur@proton.me)"
BASE = "https://bdtd.ibict.br/vufind/api/v1/search"
CAMPOS = ["id", "title", "authors", "summary", "publicationDates", "institutions",
          "urls", "formats", "languages", "subjects"]
LIMITE_PAGINA = 50

# slug, rótulo, consulta, termos que precisam aparecer no título/resumo
TEMAS = [
    ("terra", "Luta pela terra", '"reforma agrária"',
     ["reforma agraria", "questao agraria", "luta pela terra", "sem-terra",
      "assentamento", "acampamento"]),
    ("moradia", "Moradia", '"direito à moradia"',
     ["moradia", "habitacao", "despejo", "sem-teto", "cortico"]),
    ("barragens", "Barragens", 'barragens "direitos humanos"',
     ["barragem", "atingid", "rompimento", "hidreletr"]),
    ("mineracao", "Mineração", '"mineração" direitos',
     ["minerac", "mineradora", "garimpo", "minerio"]),
    ("indigenas", "Povos indígenas", '"povos indígenas" direito',
     ["povos indigenas", "indigena", "originario"]),
    ("quilombolas", "Quilombolas", 'quilombolas direito',
     ["quilombola", "quilombo", "remanescent"]),
    ("conflitos", "Conflitos fundiários", '"conflitos fundiários"',
     ["conflito fundiario", "conflitos fundiarios", "conflito agrario"]),
    ("movimentos", "Movimentos sociais", '"movimentos sociais" direito',
     ["movimentos sociais", "movimento social"]),
]


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


def busca(termo, pagina=1):
    params = [("lookfor", termo), ("type", "AllFields"),
              ("limit", str(LIMITE_PAGINA)), ("page", str(pagina))]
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
    for slug, rotulo, termo, exigir in TEMAS:
        regs, total = [], 0
        for pagina in range(1, 41):
            d = None
            for tentativa in (1, 2, 3):
                try:
                    d = busca(termo, pagina)
                    break
                except Exception as e:
                    print("[%s] tentativa %d: %s" % (slug, tentativa, str(e)[:80]))
                    time.sleep(4 * tentativa)
            if d is None:
                break
            total = d.get("resultCount") or 0
            regs.extend(d.get("records") or [])
            time.sleep(1.6)
            if len(regs) >= total or not (d.get("records") or []):
                break

        novos = 0
        for reg in regs:
            titulo = (reg.get("title") or "").strip()
            rid = reg.get("id") or ""
            if not titulo or not rid:
                continue
            fmt = (reg.get("formats") or [""])[0]
            tipo = {"masterThesis": "Dissertação", "doctoralThesis": "Tese"}.get(fmt, "")
            if not tipo:
                continue
            resumos = [x.strip() for x in (reg.get("summary") or []) if x and x.strip()]
            resumo = max(resumos, key=len) if resumos else ""
            assuntos_busca = " ".join(
                " ".join(str(x) for x in s) if isinstance(s, list) else str(s)
                for s in (reg.get("subjects") or []))
            alvo = norm(titulo + " " + resumo + " " + assuntos_busca)
            if not any(t in alvo for t in exigir):
                continue
            chave = norm(titulo)[:90]
            if chave in vistos:
                continue
            vistos.add(chave)
            ano = (reg.get("publicationDates") or [""])[0]
            urls = [u for u in (reg.get("urls") or []) if isinstance(u, str) and u.startswith("http")]
            assuntos = []
            for s in (reg.get("subjects") or []):
                if isinstance(s, list):
                    s = " ".join(str(x) for x in s)
                s = str(s).strip()
                if not s or s.upper().startswith("CNPQ::"):
                    continue
                for parte in re.split(r"[;|]", s):
                    parte = parte.strip(" .")
                    if 2 < len(parte) < 60 and parte not in assuntos:
                        assuntos.append(parte)
            itens.append({
                "id": rid,
                "titulo": re.sub(r"\s+", " ", titulo),
                "autores": autores(reg)[:3],
                "ano": ano,
                "instituicao": (reg.get("institutions") or [""])[0],
                "tipo": tipo,
                "resumo": re.sub(r"\s+", " ", resumo),
                "resumo_curto": len(resumo) < 200,
                "url": "https://bdtd.ibict.br/vufind/Record/" + rid,
                "acesso": urls[0] if urls else "",
                "urls": urls[:3],
                "palavras_chave": assuntos[:8],
                "tema": rotulo,
                "tema_slug": slug,
            })
            novos += 1
        print("[%s] %d no total, %d registros, %d novos (acumulado %d)" % (
            slug, total, len(regs), novos, len(itens)))
        time.sleep(1.4)

    itens.sort(key=lambda x: (-int(x["ano"]) if str(x["ano"]).isdigit() else 0,
                              norm(x["titulo"])))
    json.dump({"gerado_em": "2026-12-05", "fonte": "BDTD/IBICT",
               "url_fonte": "https://bdtd.ibict.br/vufind/",
               "itens": itens},
              io.open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("total:", len(itens), "->", SAIDA)


if __name__ == "__main__":
    main()
