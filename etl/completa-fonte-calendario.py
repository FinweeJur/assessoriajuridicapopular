"""Liga cada verbete à fonte original e limpa entradas corrompidas.

O blog "Aos que virão" passou a bloquear robôs (`Disallow: /`), então o corpo
dos posts NÃO é coletado aqui. O que fazemos:

1. Lemos a página pública /memoria do portal (projeto do próprio dono; robots
   permite uso de referência) e extraímos o link de cada verbete para o post.
2. Gravamos `url` e, quando falta, `fonte` na entrada correspondente.
3. Removemos entradas que não são fatos (nota editorial, referência
   bibliográfica vazada como verbete).
"""
import html
import io
import json
import re
import urllib.request

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
CALENDARIO = RAIZ + r"\dados\calendario.json"
URL_PORTAL = "https://controlepopular.com.br/memoria"
UA = "finweejur/github artur colito (pesquisa de acervo; contato: finweejur@proton.me)"

MESES = {m: i + 1 for i, m in enumerate(
    ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
     "agosto", "setembro", "outubro", "novembro", "dezembro"])}

LIXO = re.compile(
    r"^(Por que está no dia|Geopolítica da fome|Dicionário da Escravidão Negra)",
    re.I)


def limpa(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def norm(s):
    s = limpa(s).lower()
    s = re.sub(r"[^a-z0-9à-ú ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


pagina = urllib.request.urlopen(
    urllib.request.Request(URL_PORTAL, headers={"User-Agent": UA}), timeout=60
).read().decode("utf-8", "replace")

# cada bloco: ano, dia ("12 de janeiro"), título, resumo e links
BLOCO = re.compile(
    r'>(\d{3,4})</span><span[^>]*>([^<]+)</span></div>'
    r'<h3[^>]*>(.*?)</h3>'
    r'(.*?)(?=>\d{3,4}</span><span|$)', re.S)

itens = []
for m in BLOCO.finditer(pagina):
    ano = m.group(1)
    dia_txt = limpa(m.group(2))
    titulo = limpa(m.group(3))
    corpo = m.group(4)
    dm = re.search(r"(\d{1,2})\s+de\s+([a-zç]+)", dia_txt.lower())
    if not dm or dm.group(2) not in MESES:
        continue
    link = re.search(r'href="(https://aosquevirao\.home\.blog/[^"]+)"', corpo)
    itens.append({
        "diaMes": "%02d-%02d" % (MESES[dm.group(2)], int(dm.group(1))),
        "ano": ano,
        "titulo": titulo,
        "url": link.group(1) if link else "",
    })

print("verbetes com data no portal:", len(itens),
      "| com link:", sum(1 for i in itens if i["url"]))

dados = json.load(io.open(CALENDARIO, encoding="utf-8"))
antes = len(dados)
dados = [e for e in dados if not LIXO.match(e.get("titulo") or "")]
removidos = antes - len(dados)

ligados = 0
for e in dados:
    if e.get("url"):
        continue
    alvo = norm(e.get("titulo"))[:45]
    if not alvo:
        continue
    cand = [i for i in itens if i["diaMes"] == e["diaMes"]]
    if e.get("ano"):
        cand = [i for i in cand if i["ano"] == e["ano"]] or cand
    achado = None
    for i in cand:
        if i["url"] and (alvo in norm(i["titulo"]) or norm(i["titulo"])[:45] in alvo):
            achado = i
            break
    if achado:
        e["url"] = achado["url"]
        if not (e.get("fonte") or "").strip():
            e["fonte"] = "Calendário Insurgente — Aos que virão"
        ligados += 1

io.open(CALENDARIO, "w", encoding="utf-8", newline="\n").write(
    json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
print("entradas:", len(dados), "| removidas:", removidos, "| com link novo:", ligados)
print("total com url:", sum(1 for e in dados if e.get("url")))
