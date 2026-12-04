"""Enriquece dados/calendario.json com os verbetes completos do .doc do MST.

O JSON atual veio de uma versão resumida: muitos títulos são frases soltas
(“Em 1964 fez forte oposição…”) e o resumo é uma linha (“Faleceu em Itu…”).
O .doc traz o verbete inteiro, com o nome no título (“1911: Nascimento de
Nelson Werneck Sodré”) e os parágrafos da biografia.

Estratégia: para cada entrada do JSON, procurar o trecho do título no texto
do documento; quando encontra, herdar o título do verbete e montar um resumo
de até ~620 caracteres com os parágrafos daquele verbete.

Uso:
    python etl/enriquece-calendario.py "C:\\...\\Calendario.doc"
"""
import io
import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALENDARIO = os.path.join(RAIZ, "dados", "calendario.json")
CAP_RESUMO = 620
CAP_MIN = 220

sys.path.insert(0, os.path.join(RAIZ, "etl"))
from importlib import import_module
docmod = import_module("extrai-doc-calendario")


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.lower()
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def parse_heading(h):
    m = re.match(r"^(\d{4})\s*:\s*(.+)$", h.strip())
    if m:
        return m.group(1), m.group(2).strip()
    m = re.match(r"^(\d{4})\s+(.+)$", h.strip())
    if m:
        return m.group(1), m.group(2).strip()
    return "", h.strip()


def grupos_do_doc(texto):
    grupos = []
    atual = None
    for linha in texto.splitlines():
        s = linha.strip()
        if not s:
            continue
        if re.match(r"^Inter 1\b", s):
            continue  # marcador de dia/página
        m = re.match(r"^Inter 2\s+(.+)$", s)
        if m:
            bruto = m.group(1).strip()
            if re.match(r"^(Algumas obras|Saiba mais|Filme|Livros?)\b", bruto, re.I):
                atual = None
                continue
            ano, titulo = parse_heading(bruto)
            atual = {"ano": ano, "titulo": titulo, "paras": []}
            grupos.append(atual)
            continue
        if re.match(r"^Inter 3\b", s):
            atual = None
            continue
        if atual is not None:
            if re.match(r"^(JANEIRO|FEVEREIRO|MARÇO|ABRIL|MAIO|JUNHO|JULHO|AGOSTO|SETEMBRO|OUTUBRO|NOVEMBRO|DEZEMBRO)$",
                        s.upper()):
                continue
            atual["paras"].append(s)
    return [g for g in grupos if g["paras"]]


def resumo_do_grupo(g, chave):
    paras = g["paras"]
    idx = 0
    for i, p in enumerate(paras):
        if chave in norm(p):
            idx = i
            break
    # começa pelo primeiro parágrafo (quem é), mas garante o trecho do fato
    escolhidos = paras[: idx + 1] if idx else paras[:1]
    if idx > 0:
        # acrescenta o parágrafo do fato e os seguintes até o limite
        resto = paras[idx:idx + 3]
    else:
        resto = paras[1:3]
    texto = " ".join(escolhidos + [p for p in resto if p not in escolhidos])
    texto = re.sub(r"\s+", " ", texto).strip()
    # resíduos da conversão do .doc
    texto = re.sub(r"#\s*", "", texto)
    texto = texto.replace("“", '"').replace("”", '"')
    texto = re.sub(r"\s+([,.;:])", r"\1", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > CAP_RESUMO:
        # corta na última frase inteira antes do limite
        corte = texto[:CAP_RESUMO]
        fim = max(corte.rfind(". "), corte.rfind("! "), corte.rfind("? "))
        texto = corte[: fim + 1] if fim > CAP_MIN else corte.rstrip() + "…"
    return texto


def main():
    origem = sys.argv[1]
    texto = docmod.texto_do_doc(origem)
    grupos = grupos_do_doc(texto)
    print("verbetes no documento:", len(grupos))

    # índice: parágrafo normalizado -> grupo
    indice = []
    for g in grupos:
        blob = norm(" ".join(g["paras"]))
        indice.append(blob)

    dados = json.load(io.open(CALENDARIO, encoding="utf-8"))
    novos = enriquecidos = 0
    for e in dados:
        chave = norm(e.get("titulo"))[:60]
        if not chave:
            continue
        achado = None
        for i, blob in enumerate(indice):
            if chave in blob:
                achado = grupos[i]
                break
        if not achado:
            continue
        g = achado
        resumo = resumo_do_grupo(g, chave)
        if len(resumo) < 80:
            continue
        # só troca quando ganha informação
        antes = len(e.get("resumo") or "")
        if len(resumo) <= antes and g["titulo"] == e.get("titulo"):
            continue
        e["titulo"] = g["titulo"] or e["titulo"]
        e["ano"] = g["ano"] or e.get("ano") or ""
        e["resumo"] = resumo
        e["completo"] = True
        enriquecidos += 1

    io.open(CALENDARIO, "w", encoding="utf-8", newline="\n").write(
        json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
    print("enriquecidos:", enriquecidos, "de", len(dados))

    for e in dados:
        if e.get("diaMes") == "12-04":
            print(json.dumps(e, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
