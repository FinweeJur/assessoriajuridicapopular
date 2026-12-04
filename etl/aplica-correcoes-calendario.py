"""Aproveita as correções de curadoria do portal e remove verbetes vazios.

1. Lê `correcoes-mistica.ts` do repositório do Controle Popular
   (título curto e, quando houver, resumo revisado).
2. Casa por data + ano + semelhança de título.
3. Descarta resumos que são comentários editoriais ("O resumo original…").
4. Remove entradas que continuarem sem resumo.
"""
import difflib
import io
import json
import re
import unicodedata

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
CALENDARIO = RAIZ + r"\dados\calendario.json"
CORRECOES = r"X:\DevCoder\controle-popular\apps\web\lib\memoria\correcoes-mistica.ts"

META = re.compile(r"(o resumo original|o texto original tamb|essa informa..o refere|"
                  r"n[aã]o .* george jackson|revisad[oa] pela curadoria)", re.I)


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


t = io.open(CORRECOES, encoding="utf-8").read()

# cada linha: "CHAVE": {"tituloCurto":"...", "resumo":"..."},
LINHA = re.compile(r'"([0-9]{2}-[0-9]{2})\|([^|]*)\|([^"]*)":\s*\{(.*?)\},?\s*$', re.M)
CAMPO = re.compile(r'"(tituloCurto|resumo)":\s*"((?:[^"\\]|\\.)*)"')

correcoes = []
for m in LINHA.finditer(t):
    dia, ano, chave_titulo, corpo = m.groups()
    dados = {k: v.replace('\\"', '"') for k, v in CAMPO.findall(corpo)}
    correcoes.append({
        "diaMes": dia,
        "ano": "" if ano == "s/ano" else ano,
        "chave": norm(chave_titulo),
        "tituloCurto": dados.get("tituloCurto", ""),
        "resumo": dados.get("resumo", ""),
    })
print("correções lidas:", len(correcoes))

dados = json.load(io.open(CALENDARIO, encoding="utf-8"))
titulos = resumos = 0

for e in dados:
    cand = [c for c in correcoes if c["diaMes"] == e["diaMes"]]
    if e.get("ano"):
        cand = [c for c in cand if not c["ano"] or c["ano"] == e["ano"]] or cand
    if not cand:
        continue
    alvo = norm(e.get("titulo"))
    melhor, nota = None, 0.0
    for c in cand:
        if not c["chave"]:
            continue
        r = difflib.SequenceMatcher(None, alvo[:80], c["chave"][:80]).ratio()
        if r > nota:
            melhor, nota = c, r
    if not melhor or nota < 0.45:
        continue

    # título curto: só quando o nosso ainda é frase longa ou não foi enriquecido
    if melhor["tituloCurto"] and not e.get("completo"):
        if len(e.get("titulo") or "") > 70 or (e.get("titulo") or "")[:1].islower():
            e["titulo"] = melhor["tituloCurto"]
            titulos += 1

    # resumo revisado: só se o nosso é curto/vazio e o texto não é meta-comentário
    novo = melhor["resumo"].strip()
    if novo and len(novo) > len(e.get("resumo") or "") and not META.search(novo):
        e["resumo"] = novo
        resumos += 1

antes = len(dados)
dados = [e for e in dados if (e.get("resumo") or "").strip()]
vazios = antes - len(dados)

io.open(CALENDARIO, "w", encoding="utf-8", newline="\n").write(
    json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
print("títulos curtos aplicados:", titulos)
print("resumos aplicados:", resumos)
print("verbetes vazios removidos:", vazios)
print("total:", len(dados))
