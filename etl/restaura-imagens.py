"""Restaura as páginas anteriores ao aviso e aplica as URLs recuperadas."""
import html
import io
import json
import os
import re
import subprocess

RAIZ = r"X:\DevCoder\assessoriajuridicapopular"
COMMIT = "c8c0e82f1"

mapa = json.load(io.open(os.path.join(RAIZ, "dados", "imagens-recuperadas.json"),
                         encoding="utf-8"))
recuperadas = {k: v for k, v in mapa.items() if v}
perdidas = [k for k, v in mapa.items() if not v]

lista = subprocess.run(
    ["git", "-C", RAIZ, "show", "--pretty=format:", "--name-only", COMMIT],
    capture_output=True, text=True, encoding="utf-8").stdout
paginas = [f.strip() for f in lista.splitlines() if f.strip().endswith(".html")]
print("páginas no commit:", len(paginas))

AVISO = ('<figure class="reproducao indisponivel"><p class="imagem-indisponivel">'
         'Imagem não disponível no original. %s</p></figure>')

mudadas = restauradas = avisos = 0
for f in paginas:
    anterior = subprocess.run(
        ["git", "-C", RAIZ, "show", "%s^:%s" % (COMMIT, f)],
        capture_output=True).stdout.decode("utf-8", "replace")
    if not anterior:
        continue
    t = anterior
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    canon = canon.group(1) if canon else ""
    link = ('<a href="%s" target="_blank" rel="noopener">Ver no blog original</a>'
            % canon) if canon else ""

    for morta, boa in recuperadas.items():
        if morta in t:
            t = t.replace(morta, boa)
            restauradas += 1

    for morta in perdidas:
        if morta not in t:
            continue
        padrao = re.compile(
            r'<figure\b[^>]*>(?:(?!</figure>).)*?' + re.escape(morta) +
            r'(?:(?!</figure>).)*?</figure>', re.S)
        t, n = padrao.subn(AVISO % link, t)
        avisos += n
        if not n:
            t = t.replace(morta, "")

    if t != anterior:
        io.open(os.path.join(RAIZ, f), "w", encoding="utf-8", newline="\n").write(t)
        mudadas += 1

print("páginas regravadas:", mudadas, "| imagens restauradas:", restauradas,
      "| avisos:", avisos)
