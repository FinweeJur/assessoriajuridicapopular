"""Troca imagens mortas do blogue por um aviso com link para o original."""
import io
import json
import os
import re

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
STATUS = os.path.join(RAIZ, "dados", "imagens-status.json")

status = json.load(io.open(STATUS, encoding="utf-8"))
mortas = {u for u, v in status.items() if not v.get("ok")}
print("imagens mortas:", len(mortas))

AVISO = ('<p class="imagem-indisponivel">Imagem não disponível no original. '
         '%s</p>')


def canonical(t):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    return m.group(1) if m else ""


paginas = [f for f in os.listdir(RAIZ) if f.endswith(".html")]
mudadas = 0
trocas = 0
for f in paginas:
    p = os.path.join(RAIZ, f)
    t = io.open(p, encoding="utf-8").read()
    original = t
    canon = canonical(t)
    link = ('<a href="%s" target="_blank" rel="noopener">Ver no blog original</a>'
            % canon) if canon else ''

    for u in mortas:
        if u not in t:
            continue
        # figure inteira que contém a imagem
        padrao = re.compile(
            r'<figure\b[^>]*>(?:(?!</figure>).)*?' + re.escape(u) +
            r'(?:(?!</figure>).)*?</figure>', re.S)
        novo = '<figure class="reproducao indisponivel">' + (AVISO % link) + '</figure>'
        t, n = padrao.subn(novo, t)
        trocas += n
        if n:
            continue
        # imagem solta
        t = t.replace(u, "")

    if t != original:
        io.open(p, "w", encoding="utf-8", newline="\n").write(t)
        mudadas += 1

print("páginas alteradas:", mudadas, "| figuras trocadas:", trocas)
