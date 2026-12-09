# Férias da rep

Objetivo: uma planilha interativa para os moradores da rep marcarem os dias em que ficam em casa nas férias (1º de dezembro a 1º de março), com uma visão geral bem visual de quem está em casa em cada dia. Ideia em [REP-0027](../../ideas/REP-0027-ferias-rep/IDEA.md).

## O que tem aqui
- `app/index.html`: o site inteiro, uma página estática sem dependências externas. Na publicação do mapa fica em `ferias-rep/`.
- `app/planilha.gs`: o código do Google Apps Script que transforma uma planilha do Google no "banco de dados" da rep. O site oferece um botão para copiar esse código.

## As abas
- **Visão geral**: placar com ícones (em casa hoje, dias de casa vazia, dia mais cheio, quem falta marcar), o **mapa da casa** (um calendário por mês em que a cor de cada dia mostra quantos estão em casa, vermelho quando ninguém fica), os rostos de quem está em casa no dia tocado e **quem fica quando** (uma barra por pessoa, na cor dela: cheia = em casa, listrada = talvez, linha com ✈️ = fora).
- **Minhas datas**: cada pessoa escolhe o nome, escolhe o pincel (em casa, talvez, fora, apagar) e toca nos dias de um calendário por mês. No computador dá para clicar e arrastar um período. Também há um formulário "de / até" para marcar um período de uma vez.
- **Moradores**: adicionar, editar (nome, bichinho e cor) e remover.
- **Planilha**: passo a passo para ligar o site a uma planilha do Google, o link para mandar no grupo e o período das férias.

## Onde ficam os dados
Em nenhum lugar deste repositório. Há dois modos:
1. **Modo teste**: sem planilha ligada, tudo fica no navegador de quem abriu (localStorage).
2. **Planilha da rep**: alguém da rep cria uma planilha, cola `app/planilha.gs` em Extensões → Apps Script e implanta como App da Web ("Executar como: eu", "Quem pode acessar: qualquer pessoa"). O endereço `/exec` vai no link compartilhado (`ferias-rep/#planilha=...`), não no código. A aba "Férias" da planilha fica com uma linha por morador e uma coluna por dia (`casa`, `talvez`, `fora`), colorida, e pode ser editada à mão.

Para não precisar cadastrar um por um, o link pode levar os nomes: `ferias-rep/#moradores=Ana,Bia,Caio` preenche a lista quando ela ainda está vazia (dá para juntar com `&planilha=...`). Assim os nomes também não entram no código.

Quem tem o link consegue ver e editar as datas. Por isso ele deve circular só no grupo da rep.

## Usar localmente
`cd app && python -m http.server` e abra http://localhost:8000. Sem planilha, a página entra no modo teste.
