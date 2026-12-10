# Passagem de trabalho

- Data e participante: 2026-12-10, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem)
- Ideia e Issue: REP-0026, sem Issue
- Branch, commit e PR: claude/project-thread-ovcd50
- Objetivo desta contribuição: repensar a estrutura do site do monitor agora que há 10 tipos de peça, leitura diária de quatro deles e várias fontes, mantendo o que já era bom.

## O que mudou
- `app/index.html` (nova visão geral): frase gerada dos dados, um cartão por peça (variação em 3 meses, 12 meses ou desde jul–ago/2025, à escolha), gráfico com todos os tipos na mesma régua, as categorias que mais subiram e mais caíram, o preço de hoje na KaBuM e atalhos para "Importar" e "Fontes e método".
- `app/ram.html`: a antiga `index.html` da memória, na ordem resumo, desde 2022, hoje na loja, produtos, mercado mundial e notícias. A comparação entre fontes e as explicações saíram daqui. A lista de produtos começa com 12 em vez de 30.
- `app/peca.html` (antiga `componente.html`, agora com o conteúdo de `historico.html`): uma página para cada uma das outras 9 peças. A frase e os três números do topo vêm do histórico desde 2022, então já respondem "subiu ou caiu" mesmo com um dia só de leitura da KaBuM. Abaixo, o gráfico e a tabela por categoria e, em placa de vídeo, processador e SSD, a leitura diária por chip, modelo ou faixa.
- `app/fontes.html` (nova): tabela de cada fonte com a data da última leitura (lida dos próprios arquivos), o gráfico "As fontes batem?" e as explicações, cada uma com âncora (`fontes.html#pangoly`, `#kabum`...).
- `app/internacional.html`: só o título e a navegação.
- `app/componente.html` e `app/historico.html`: redirecionam os endereços antigos.
- `app/painel.js`: lista `PECAS` (10 peças), barra em dois andares (menu do site e fila de peças), e as funções do Pangoly que eram de `historico.html` (`pangolyTipo`, `indiceTipo`, `nomeCategoria`). `app/painel.css`: barra, cartões, ranking, atalhos.
- Nenhum arquivo de `dados/`, `coleta/` ou `tests/` mudou.

## Verificações e evidências
- `python -m unittest discover -s tests`: 60 testes passam.
- Chromium (Playwright), 1280 px e 390 px, claro e escuro: `index.html`, `ram.html`, `peca.html` (as 9 peças), `fontes.html`, `internacional.html` e os dois redirecionamentos, sem erros de script e sem rolagem horizontal. Os dois 404 de `peca.html?c=gpu|cpu|ssd` (arquivos do Arquivo da Internet que ainda não existem) já existiam.
- Interações testadas: troca de referência na visão geral, seleção de peças e de período no gráfico, clique no cartão, medida em índice e seleção pela tabela em `peca.html`, ordem, detalhe de chip, busca, detalhe de produto na memória, `fontes.html#kabum` abrindo a explicação, DDR4/DDR5 na comparação de fontes.
- Números de 10/12/2026 na visão geral, em 12 meses: memória 3,2×, HD 2,3×, SSD 2,3×, placa de vídeo +50%; as outras seis peças entre −1% e −15%.
- Não verificado: a página publicada (só muda depois do merge) e leitores de tela.

## Pendências e bloqueios
- A visão geral baixa os 10 arquivos semanais do Pangoly (1,4 MB sem compressão). Se pesar no celular, o coletor pode gravar um resumo pronto.
- No processador, cada modelo tem um produto só na leitura da KaBuM, então ele não aparece no "Hoje na loja" da visão geral.
- As categorias do Pangoly e os grupos da KaBuM continuam sendo recortes diferentes (família contra modelo); a página mostra os dois, um embaixo do outro, sem cruzar.

## Próxima ação concreta
Revisar o PR e, depois do merge, conferir https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/ no celular.

## Estado da tarefa
Pronto para revisão.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu e conduziu; Claude Code entra só como ferramenta.
