# Revisão crítica do site — 5 de dezembro de 2026

Varredura completa dos 860+ arquivos HTML, do índice (`_indice.json`), das
referências e das páginas geradas. Objetivo: encontrar erros de autoria, seção,
tag, resumo, título, link, âncora e referência.

## Método

1. `etl/audita-acervo.py` — cobertura blog × acervo, canonicals, colisões.
2. Script de auditoria (links, âncoras, metadados, ids duplicados, títulos,
   resumos, autores, seções, tags, referências).
3. Amostragem manual das fichas de tese e dos cartões de acervo.

## Resultados por eixo

### Acervo e canonicals

- 790/790 textos, 0 lacunas, 0 canonicals repetidos, 0 colisões de seção.
- Distribuição por ano confere com o blog em todos os anos.

### Autores

- 30 autores com textos, todos com página (`autor-*.html`).
- 10 páginas são de autores **só da bibliografia** (Lyra Filho, Wolkmer,
  Flávia Carlet, José Geraldo, Luiz Gama, Esperança Garcia, Teixeira de
  Freitas, Miguel Baldez, Vladimir de Carvalho Luz, Eugênio Lyra). Não são
  erro, mas não aparecem em `autores.html` — pendência de navegação.
- Removidas 3 páginas órfãs de geração antiga: `autor-anonimo.html`,
  `autor-adminblogueajpopular.html`, `autor-unknown.html` (sem link em
  nenhuma página).

### Seções

- 218 movimentos sociais · 186 AJP · 136 direitos humanos · 136 educação
  popular · 114 teoria crítica. Nenhum texto sem seção.

### Títulos

- 0 vazios, 0 com entidade HTML. 9 acima de 120 caracteres (herdados do blog).
- 7 títulos repetidos (`Mostra o que ninguém vê` 7x, `Coluna de Jacques
  Alfonsin` 4x etc.). São séries reais do blogue, com slugs distintos — não é
  duplicata de conteúdo.

### Resumos

- 0 vazios. 4 resumos repetiam apenas o título; corrigidos com descrição
  factual do tipo de publicação (imagem/vídeo), sem inventar conteúdo:
  `pinheirinho`, `defensoria-publica-em-sc`,
  `saju-uma-historia-de-extensao`, `mercedes-sosa-e-sebastiao-salgado`.

### Tags / palavras-chave

- O acervo usa apenas **23 palavras-chave**, herdadas da classificação antiga:
  `educação` (295), `assessoria jurídica popular` (168), `água` (141)…
- **Problema identificado:** `água` é ruído (entra em posts que só citam
  água de passagem). As tags não descrevem bem o texto.
- Correção feita nas **teses**: as `subjects` cruas da BDTD foram trocadas por
  até dois rótulos do vocabulário do acervo, com regras contextuais
  (ex.: `gênero` não casa com “subgênero/gênero musical”; `movimentos sociais`
  exige a expressão).
- **Pendência:** refazer as tags dos 790 posts. A reanálise com GLM já existe
  (`dados/reanalise-glm.jsonl`, 782 posts) e pode alimentar essa troca.

### Links e âncoras

- 0 imagens ausentes.
- Corrigidos: 5 âncoras mortas (`biblioteca.html#teses-capes`,
  `#ipdms`, `#renap`, `ia.html#referencias`, panorama do dossiê).
- Removido link `mms://` morto no post das Jornadas Bolivarianas.
- `{{FONTE_URL}}`: só no `_modelo.html`, que recebeu `noindex`.
- Removido `radio-markup.html`, fragmento de HTML sem `<head>` publicado por
  engano e sem links.
- **Pendência:** `teses-lutas.html` (link já publicado; página em construção
  pela coleta da BDTD).

### Metadados

- 3 páginas reais sem `description`: `glossario.html`, `ia.html`,
  `linha-do-tempo.html` — corrigidas.
- 11 páginas sem `<h1>` são stubs de redirecionamento (`noindex`), o que é
  correto.
- 0 ids duplicados; 0 páginas com mais de um `<h1>`.

### Referências

- 524 fichas. 0 sem título; **35 sem autor** e **271 sem ano**.
- A revisão ABNT anterior (`docs/REFERENCIAS-ABNT-REVISAO.md`) já apontava
  16/30 defeitos graves no gerador (imprenta, ordem de autores, contagens).
  O gerador não foi alterado nesta rodada.

## O que foi corrigido nesta revisão

| Item | Antes | Depois |
|---|---|---|
| Âncoras internas | 5 sem destino | 0 |
| Link `mms://` | 1 link morto | removido |
| Resumos repetindo título | 4 | 0 |
| `description` ausente | 3 páginas reais | 0 |
| Páginas órfãs | 3 de autor + 1 fragmento | removidas |
| Template público | `_modelo.html` indexável | `noindex` |
| Tags de tese | subjects cruas da BDTD | vocabulário do acervo |

## Pendências recomendadas (ordem de impacto)

1. **Tags dos 790 posts**: substituir as 23 palavras antigas por 2–3 termos
   derivados de título+resumo (mesma regra das teses) ou usar a reanálise GLM.
2. **Referências sem autor/ano** (35 e 271): completar a partir do texto-fonte
   ou marcar como “s.d.”/“s.n.” de forma consistente.
3. **Gerador ABNT**: aplicar as correções de `REFERENCIAS-ABNT-REVISAO.md`.
4. **Autores da bibliografia** em `autores.html`: hoje as 10 páginas existem
   mas não são listadas.
5. **Títulos longos** (9 com mais de 120 caracteres): truncar só na exibição,
   preservando o título original no post.
