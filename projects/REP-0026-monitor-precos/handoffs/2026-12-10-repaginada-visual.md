# Passagem de trabalho

- Data e participante: 2026-12-10, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem)
- Ideia e Issue: REP-0026, sem Issue
- Branch, commit e PR: claude/project-thread-8pwq7a
- Objetivo desta contribuição: deixar o site do monitor menos denso e mais visual, organizado por componente, sem mudar os dados nem a coleta.

## O que mudou
- `app/painel.css` e `app/painel.js` (novos): visual e código comuns às duas páginas. Barra fixa de componentes (Memória RAM ativa; placa de vídeo, processador e SSD como "em breve"), tema claro/escuro lembrado entre visitas, gráfico de linha com rótulo no fim de cada série e marcadores de notícia, minigráficos.
- `app/index.html` (RAM no Brasil): a resposta virou uma faixa de uma frase com estado ("No pico", "Recuando", "Em parte") e três leituras grandes; seção nova "Quanto custa um pente hoje" (faixa e mediana por capacidade, de `indice.csv`); notícias mostram as 4 mais recentes e recolhem o resto; "De onde vêm os dados" virou lista recolhida. O link de cada cópia arquivada saiu da dica do gráfico (não dava para clicar) e foi para uma lista no detalhe do produto.
- `app/internacional.html` (Trazer de fora): comparação por origem em barras; regras de importação em linha do tempo com as alíquotas em destaque; exemplo de custo em barras empilhadas (produto, imposto de importação, ICMS) com a tabela completa recolhida; lista de anúncios começa com 12 e tem "mostrar mais"; abre no tipo de memória que tem mais origens com leitura.
- `app/componente.html` (novo): página única para placa de vídeo, processador e SSD (`?c=gpu|cpu|ssd`), lendo `app/dados/componentes/<id>/` no formato combinado com a frente da coleta (PR 75): `indice.csv`, `indice_arquivo.csv`, `produtos.json`, `precos.csv`, `arquivo.csv`. As abas da barra ligam sozinhas quando a pasta do componente tem índice com linhas.
- `app/fontes/`: Bricolage Grotesque e Figtree (SIL OFL, licenças na pasta), servidas pelo próprio site. Nenhuma dependência externa.
- Os textos explicativos foram mantidos; só mudaram de lugar ou ficaram recolhidos. Nenhum arquivo de `dados/` nem de `coleta/` foi alterado.

## Verificações e evidências
- `python -m unittest discover -s tests`: 43 testes passam.
- As duas páginas abertas no Chromium (Playwright) em 1280 px e 390 px, tema claro e escuro: sem erros no console, sem rolagem horizontal. Testados: dica do gráfico, marcadores de notícia, medida/capacidade/período, troca do item do spot, filtros e busca de produtos, detalhe do produto, pontos de notícia por modelo, troca e persistência do tema, DDR4/DDR5 e os quatro exemplos de imposto, "mostrar mais" dos anúncios.
- `componente.html` testada com dados de ensaio (não incluídos) gerados pelas funções `salvar_dia` e `salvar_arquivo` do coletor do PR 75: sem dados (aviso e abas "em breve"), uma leitura só (comparação do dia no lugar do gráfico) e com histórico (frase, gráfico, tabela, detalhe).
- Não verificado: a página publicada (só muda depois do merge) e leitores de tela.

## Pendências e bloqueios
- As abas de placa de vídeo, processador e SSD só ligam depois que o PR 75 entrar e a coleta diária rodar. Falta conferir a página com os dados reais.
- A visão "Trazer de fora" tem poucas séries enquanto o histórico da China e dos EUA não for ampliado.

## Próxima ação concreta
Revisar o PR e, depois do merge, conferir https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/ no celular.

## Estado da tarefa
Pronto para revisão.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu e conduziu; Claude Code entra só como ferramenta.
