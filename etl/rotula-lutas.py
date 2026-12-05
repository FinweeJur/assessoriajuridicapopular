"""Troca as palavras-chave da BDTD por rótulos do vocabulário do acervo AJP.

As `subjects` da BDTD trazem áreas do CNPq e termos genéricos ("Identidade",
"Território") que fogem do recorte do blog. Aqui cada tese é rotulada com os
temas do próprio site, a partir do título e do resumo.
"""
import io
import json
import os
import re
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados", "teses-lutas.json")

# rótulo exibido -> padrões (texto normalizado, sem acento)
ROTULOS = [
    ("Reforma agrária", [r"reforma agraria", r"questao agraria", r"sem-terra",
                         r"assentamento", r"acampamento", r"latifundio"]),
    ("Direito à moradia", [r"moradia", r"habitacao", r"despejo", r"sem-teto",
                           r"ocupacao urbana", r"cortico", r"favela"]),
    ("Direito à cidade", [r"direito a cidade", r"urbanistic", r"estatuto da cidade",
                          r"planejamento urbano", r"espaco urbano"]),
    ("Barragens", [r"barrage", r"hidreletr", r"rompimento", r"atingid"]),
    ("Mineração", [r"minerac", r"mineradora", r"garimpo", r"minerio"]),
    ("Povos indígenas", [r"indigena", r"povos originarios", r"aldeia", r"demarcac",
                         r"terras indigenas"]),
    ("Quilombolas", [r"quilombola", r"quilombo", r"remanescent"]),
    ("Movimentos sociais", [r"\bmovimentos? sociais?\b"]),
    ("Assessoria jurídica popular", [r"assessoria juridica", r"ajup", r"advocacia popular",
                                     r"advogad[oa] popular"]),
    ("Direito insurgente", [r"direito insurgente", r"insurgencia", r"insurgente"]),
    ("Direito Achado na Rua", [r"direito achado na rua"]),
    ("Uso tático do direito", [r"uso tatico do direito", r"uso tatico"]),
    ("Pluralismo jurídico", [r"pluralismo juridico"]),
    ("Positivismo de combate", [r"positivismo de combate"]),
    ("Pesquisa socialmente orientada", [r"pesquisa socialmente orientada",
                                         r"pesquisa participativa", r"pesquisa acao",
                                         r"pesquisa militante"]),
    ("Extensão universitária", [r"extensao universitaria", r"extensao popular"]),
    ("Educação popular", [r"educacao popular", r"pedagogia", r"paulo freire"]),
    ("Educação jurídica", [r"ensino juridico", r"educacao juridica", r"formacao juridica"]),
    ("Gênero", [r"mulheres?\b", r"feminis", r"patriarcado",
                 r"identidade de genero", r"violencia de genero",
                 r"relacoes de genero", r"estudos de genero",
                 r"igualdade de genero"]),
    ("Racismo", [r"racismo", r"racial", r"negritude", r"populacao negra"]),
    ("Trabalho", [r"trabalhista", r"sindical", r"precariz", r"uberiz", r"greve"]),
    ("Criminalização", [r"criminalizac", r"encarcera", r"prisao", r"penal"]),
    ("Meio ambiente", [r"ambiental", r"socioambiental", r"ecolog", r"clima"]),
    ("Água", [r"\bagua\b", r"bacia hidrografica", r"saneamento"]),
    ("Saúde", [r"\bsus\b", r"saude publica", r"pandemia"]),
    ("Comunicação", [r"comunicac", r"midia", r"imprensa", r"radio"]),
    ("Religiosidade", [r"religia", r"igreja", r"candomble", r"teologia"]),
    ("Arte e cultura", [r"poesia", r"literatura", r"cinema", r"teatro", r"musica"]),
    ("Migração", [r"migrac", r"imigrac", r"refugiad"]),
    ("Infância e juventude", [r"crianc", r"adolescent", r"juventude"]),
    ("Alimentação", [r"alimentac", r"soberania alimentar", r"agroecolog"]),
    ("Rede e organização", [r"rede de advocacia", r"renap", r"ipdms", r"renaju"]),
]

RE = [(rotulo, [re.compile(p) for p in pats]) for rotulo, pats in ROTULOS]
PRIORIDADE = {r: i for i, (r, _) in enumerate(ROTULOS)}


def norm(s):
    t = unicodedata.normalize("NFD", s or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


d = json.load(io.open(DADOS, encoding="utf-8"))
mudou = 0
for i in d["itens"]:
    texto = norm((i.get("titulo") or "") + " " + (i.get("resumo") or ""))
    achados = []
    for rotulo, regs in RE:
        hits = sum(1 for rx in regs if rx.search(texto))
        if not hits:
            continue
        # rótulos genéricos só entram com dois sinais no texto
        if rotulo in {"Trabalho", "Comunicação", "Infância e juventude",
                      "Saúde", "Alimentação", "Arte e cultura"} and hits < 2:
            continue
        achados.append((hits, rotulo))
    achados.sort(key=lambda x: (-x[0], PRIORIDADE[x[1]]))
    achados = [r for _, r in achados]
    # não repete o tema da seção e limita a três
    achados = [a for a in achados if norm(a) != norm(i.get("tema"))]
    if not achados:
        achados = [i.get("tema") or "Acervo AJP"]
    i["palavras_chave"] = achados[:2]
    mudou += 1

io.open(DADOS, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("rotulados:", mudou)
for i in d["itens"][:5]:
    print("  %-60s %s" % (i["titulo"][:58], ", ".join(i["palavras_chave"])))
