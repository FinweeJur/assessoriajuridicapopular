"""Monta a página 'Teses e dissertações' a partir de dados/teses-bdtd.json.

Fonte: BDTD/IBICT (https://bdtd.ibict.br/vufind/). Cada cartão traz título,
autoria, instituição, ano, tipo e resumo, com link para o registro na BDTD.
"""
import html
import io
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados", "teses-bdtd.json")
BASE = os.path.join(RAIZ, "biblioteca.html")
SAIDA = os.path.join(RAIZ, "teses.html")

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def esc(t):
    return html.escape(str(t or ""), quote=False)


def resumo_ok(t):
    t = (t or "").strip()
    if len(t) < 160:
        return False
    if re.match(r"^(Dissertação|Tese|Programa de Pós|Dissertacao)\b", t, re.I):
        return False
    return True


d = json.load(io.open(DADOS, encoding="utf-8"))
itens = [i for i in d["itens"] if resumo_ok(i.get("resumo"))]

grupos = {}
for i in itens:
    grupos.setdefault(i["tema"], []).append(i)

ordem = sorted(grupos.items(), key=lambda kv: -len(kv[1]))
atalhos = "".join('<a href="#t-%s">%s</a>' % (esc(re.sub(r"\W+", "-", t.lower())), esc(t))
                  for t, _ in ordem)


def cartao(i):
    autores = ", ".join(i.get("autores") or []) or "Autoria não informada"
    meta = " · ".join(x for x in [autores, i.get("instituicao"),
                                  i.get("ano")] if x)
    return """
    <article class="cartao tese">
      <span class="etiqueta">%s</span>
      <h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>
      <p class="tese__meta">%s</p>
      <details class="tese__resumo">
        <summary>Ler o resumo</summary>
        <p>%s</p>
      </details>
      <p class="tese__fonte"><a href="%s" target="_blank" rel="noopener">Abrir na BDTD</a></p>
    </article>""" % (esc(i.get("tipo")), esc(i["url"]), esc(i["titulo"]),
                     esc(meta), esc(i["resumo"]), esc(i["url"]))


blocos = []
for tema, lista in ordem:
    lista.sort(key=lambda x: (-int(x["ano"]) if str(x["ano"]).isdigit() else 0,
                              x["titulo"].lower()))
    ident = re.sub(r"\W+", "-", tema.lower())
    blocos.append("""<section class="secao" id="t-%s" aria-labelledby="t-%s-titulo">
      <div class="secao__cabeca"><h2 id="t-%s-titulo">%s</h2>
      <p class="secao__nota">%d registros na BDTD</p></div>
      <div class="grade-3">%s</div>
    </section>""" % (ident, ident, ident, esc(tema), len(lista),
                     "".join(cartao(i) for i in lista)))

corpo = """
  <nav class="migalha" aria-label="Você está em"><a href="index.html">Início</a>
    <span aria-hidden="true">/</span> <a href="biblioteca.html">Biblioteca</a>
    <span aria-hidden="true">/</span> <span aria-current="page">Teses e dissertações</span></nav>
  <section class="hero hero--texto colecao-hero">
    <div class="hero__foto" style="background-image:url('fotos/eventos/2014-minicurso-em-advocacia-popular-na-uem-024.jpg')" aria-hidden="true"></div>
    <div class="hero__veu" aria-hidden="true"></div>
    <div class="hero__interno">
      <p class="olho"><span class="olho__ponto" aria-hidden="true"></span>Biblioteca</p>
      <h1>Teses e dissertações</h1>
      <p class="lead">%d pesquisas de mestrado e doutorado sobre os temas do acervo,
      colhidas na Biblioteca Digital Brasileira de Teses e Dissertações (BDTD/IBICT).</p>
    </div>
  </section>
  <div class="miolo">
    <p class="colecao__nota">Levantamento feito na BDTD por assunto, em
    <time datetime="2026-12-04">4 de dezembro de 2026</time>: assessoria jurídica
    popular, advocacia popular, Direito Achado na Rua, direito insurgente,
    pluralismo jurídico, educação popular, movimentos sociais, terra, moradia,
    barragens, mineração, povos indígenas, quilombolas e conflitos fundiários.
    O resumo é o da própria BDTD; o link leva ao registro original.</p>
    <nav class="colecao__atalhos" aria-label="Temas">%s</nav>
    %s
    <section class="secao" aria-labelledby="como-titulo">
      <div class="secao__cabeca"><h2 id="como-titulo">Como procurar mais</h2></div>
      <p>Use a BDTD para busca livre por autor, programa ou palavra-chave, e o
      acervo AJP para os textos que discutem essas pesquisas:
      <a href="acervo.html">todos os textos</a> ·
      <a href="referencias-citadas.html">referências citadas</a> ·
      <a href="autores.html">autores</a>.</p>
      <p><a class="botao" href="https://bdtd.ibict.br/vufind/" target="_blank" rel="noopener">Abrir a BDTD</a></p>
    </section>
  </div>
""" % (len(itens), atalhos, "\n".join(blocos))

t = io.open(BASE, encoding="utf-8").read()
t = re.sub(r"<title>.*?</title>",
           "<title>Teses e dissertações · Biblioteca · AJP</title>", t, count=1, flags=re.S)
t = re.sub(r'<meta name="description" content="[^"]*"',
           '<meta name="description" content="Teses e dissertações da BDTD sobre assessoria jurídica popular, direito insurgente, terra, moradia, barragens e povos indígenas."',
           t, count=1)
t = re.sub(r"<main\b[^>]*>.*?</main>",
           lambda m: '<main id="conteudo">\n%s\n</main>' % corpo, t, count=1, flags=re.S)
io.open(SAIDA, "w", encoding="utf-8", newline="\n").write(t)
print("teses.html:", len(t), "bytes |", len(itens), "registros |", len(ordem), "temas")
