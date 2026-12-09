# Passagem de trabalho

- Data e participante: 2026-12-09, PedroCamargoLINCE (Pedro)
- Agente/ambiente (opcional): Claude Code; coleta e histórico rodando no GitHub Actions
- Ideia e Issue: REP-0026, sem Issue
- Branch, commit e PR: claude/project-thread-cr71f4
- Objetivo desta contribuição: dois anos de histórico real de preço de RAM no Brasil e um painel que responda direto "a RAM baixou?"

## O que mudou
- `coleta/historico_arquivo.py`: busca no Arquivo da Internet as páginas de memória DDR4/DDR5 da KaBuM, Pichau e Terabyte, abre até uma cópia por mês de cada uma e lê o preço. Agora roda em paralelo, tem orçamento de tempo, grava o índice a cada rodada, começa pelos meses mais recentes e lembra as cópias sem preço para não abri-las de novo.
- `.github/workflows/monitor-precos-historico.yml`: roda o histórico todo domingo e sob demanda.
- `app/index.html`: painel redesenhado. Resposta calculada no topo com três cartões, gráfico mês a mês (R$/GB ou R$ por produto, com aviso de amostra pequena), spot mundial com tabela clicável, tabela de produtos com minigráfico, ordenação, busca, marketplace opcional e detalhe com link de cada cópia arquivada; leitura em cartões no celular.
- `app/dados/arquivo.csv` e `indice_arquivo.csv`: preços reais das cópias; `indice.csv`, `precos.csv`, `produtos.json`, `spot.csv`: primeira coleta automática real (09/12/2026).

## Verificações e evidências
- Coleta diária rodou no Actions em 09/12/2026 e gravou os dados (commit fd86547): mediana DDR4 R$ 85,00/GB (56 produtos), DDR5 R$ 174,69/GB (52 produtos), spot DDR4 8Gb 3200 US$ 40,696.
- Histórico: rodadas no Actions em 09/12/2026 (detalhes no STATUS.md).
- `python -m unittest discover -s tests` passa.
- Página aberta no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; filtros, ordenação, "mostrar mais", busca e detalhe do produto testados.
- Página publicada respondeu HTTP 200 em https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/ em 09/12/2026.

## Pendências e bloqueios
Ver STATUS.md.

## Próxima ação concreta
Revisar o PR com outra pessoa e, depois do merge, conferir a página publicada.

## Estado da tarefa
Pronto para revisão.
