"""Lê o .doc do Calendário Histórico (MST) e devolve o texto puro.

Word 97-2003 é um arquivo OLE2; o texto vive no stream `WordDocument`,
recortado pela *piece table* do FIB. Lemos a tabela (1Table/0Table) em vez de
tentar adivinhar o encoding.

Uso:
    python etl/extrai-doc-calendario.py "C:\\...\\arquivo.doc" saida.txt
"""
import io
import struct
import sys

import olefile


def texto_do_doc(caminho):
    ole = olefile.OleFileIO(caminho)
    wd = ole.openstream("WordDocument").read()
    flags = struct.unpack_from("<H", wd, 0x0A)[0]
    tabela = "1Table" if (flags >> 9) & 1 else "0Table"
    tab = ole.openstream(tabela).read()

    fcClx, lcbClx = struct.unpack_from("<II", wd, 0x01A2)
    clx = tab[fcClx:fcClx + lcbClx]

    i = 0
    while i < len(clx) and clx[i] == 0x01:
        cb = struct.unpack_from("<H", clx, i + 1)[0]
        i += 3 + cb
    if i >= len(clx) or clx[i] != 0x02:
        raise ValueError("CLX sem Pcdt")
    lcb = struct.unpack_from("<I", clx, i + 1)[0]
    plc = clx[i + 5:i + 5 + lcb]
    n = (lcb - 4) // 12
    cps = list(struct.unpack_from("<%dI" % (n + 1), plc, 0))
    pcds = plc[(n + 1) * 4:]

    partes = []
    for k in range(n):
        qtd = cps[k + 1] - cps[k]
        fc = struct.unpack_from("<I", pcds, k * 8 + 2)[0]
        comprimido = bool(fc & 0x40000000)
        fc &= 0x3FFFFFFF
        if comprimido:
            partes.append(wd[fc // 2:fc // 2 + qtd].decode("cp1252", "replace"))
        else:
            partes.append(wd[fc:fc + qtd * 2].decode("utf-16-le", "replace"))

    texto = "".join(partes)
    for velho, novo in (("\r", "\n"), ("\x0b", "\n"), ("\x0c", "\n"),
                        ("\x07", "\t"), ("\x13", ""), ("\x14", ""), ("\x15", "")):
        texto = texto.replace(velho, novo)
    return texto


if __name__ == "__main__":
    origem = sys.argv[1]
    destino = sys.argv[2] if len(sys.argv) > 2 else "calendario-doc.txt"
    t = texto_do_doc(origem)
    io.open(destino, "w", encoding="utf-8", newline="\n").write(t)
    print("texto:", len(t), "caracteres ->", destino)
