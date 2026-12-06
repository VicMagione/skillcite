# Slides da apresentação

Os slides (8, um por bloco do [roteiro](../ROTEIRO.md)) ficam em https://claude.ai/artifact/5PaRFfK1RNTcicX5vL69sQ, com as falas resumidas nas notas do apresentador.

Para apresentar fora do navegador, exporte pela própria página dos slides para PowerPoint (`.pptx`) ou PDF e salve o arquivo nesta pasta. O PDF exportado está em [`jornada-tp1-tp3.pdf`](jornada-tp1-tp3.pdf).

## Fonte

`fonte/` guarda o código dos slides como foi publicado, para revisão no repositório:

| Arquivo | Conteúdo |
|---|---|
| `fonte/deck.json` | ordem dos slides, seções e fontes tipográficas |
| `fonte/deck.css` | estilo comum (cores, tipografia, tabelas, cartões) |
| `fonte/slides/*.html` | um arquivo por slide, com as notas do apresentador em `<aside>` |

O slide `tp3-integracao` usa a Figura 1 do artigo (`artigo/figuras/arquitetura.png`), referenciada pelo endereço do arquivo enviado à página (`/_blob/...`); fora da página, a imagem não aparece.
